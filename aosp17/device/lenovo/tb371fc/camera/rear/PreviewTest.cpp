// SPDX-License-Identifier: Apache-2.0
// No frame data leaves the device. Test a real Android YCbCr buffer across CPU locks.
#include <android/hardware_buffer.h>
#include <dirent.h>
#include <time.h>

#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>

#include "Rear.h"

using namespace tb371fc;

namespace {
constexpr auto kRead = AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN;
constexpr auto kWrite = AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN;
constexpr unsigned kFrames = 30;

struct Test {
    AHardwareBuffer *target;
    std::vector<uint8_t> previous;
    uint32_t sequence = 0;
    int64_t first = 0, last = 0, totalNs = 0, maxNs = 0;
    size_t changed = 0;
    unsigned completed = 0;
    unsigned minY = 255, maxY = 0;
};

int64_t now() {
    timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

int check(Test &test, const AHardwareBuffer_Planes &out) {
    if (out.planeCount != 3) return -EPROTO;
    size_t changed = 0;
    for (unsigned i = 0; i < 3; ++i) {
        const auto &p = out.planes[i];
        unsigned width = kPreviewWidth >> (i != 0);
        unsigned height = kPreviewHeight >> (i != 0);
        for (size_t row = 0; row < height; ++row) {
            auto line = static_cast<uint8_t *>(p.data) + row * p.rowStride;
            for (size_t col = 0; col < width; ++col) {
                unsigned sample = line[col * p.pixelStride];
                if (sample < 16 || sample > (i ? 240 : 235)) return -ERANGE;
                if (!i) {
                    test.minY = std::min(test.minY, sample);
                    test.maxY = std::max(test.maxY, sample);
                    auto &prev = test.previous[row * width + col];
                    changed += prev != sample;
                    prev = sample;
                }
            }
        }
    }
    if (!changed) return -ENODATA;
    if (test.completed) test.changed += changed;
    return 0;
}

int process(void *context, const Frame &f) {
    Test &test = *static_cast<Test *>(context);
    if (f.timestampNs <= test.last || (test.completed && f.sequence != test.sequence + 1)) {
        fprintf(stderr, "discontinuity seq %u -> %u deltaNs=%lld\n", test.sequence, f.sequence,
                (long long)(f.timestampNs - test.last));
        return -EPROTO;
    }
    if (!test.completed) test.first = f.timestampNs;
    AHardwareBuffer_Planes out{};
    int rc = AHardwareBuffer_lockPlanes(test.target, kWrite, -1, nullptr, &out);
    if (rc) {
        fprintf(stderr, "write lock %d\n", rc);
        return rc;
    }
    if (!test.completed)
        printf("raw GRBG10P %ux%u row=%u bytes=%zu seq=%u YUV %ux%u planes=%u\n", kWidth, kHeight,
               f.stride, f.bytes, f.sequence, kPreviewWidth, kPreviewHeight, out.planeCount);
    if (out.planeCount != 3) rc = -EPROTO;
    Plane dst[3]{};
    for (unsigned i = 0; !rc && i < 3; ++i) {
        auto &p = out.planes[i];
        if (!test.completed) printf("plane %u row=%u step=%u\n", i, p.rowStride, p.pixelStride);
        unsigned width = kPreviewWidth >> (i != 0);
        unsigned height = kPreviewHeight >> (i != 0);
        if (!p.data || !p.pixelStride || p.rowStride < (width - 1) * p.pixelStride + 1) {
            rc = -EPROTO;
            break;
        }
        dst[i] = {static_cast<uint8_t *>(p.data), p.rowStride, p.pixelStride};
        for (size_t r = 0; r < height; ++r) {
            auto line = dst[i].data + p.rowStride * r;
            for (size_t c = 0; c < width; ++c) line[c * p.pixelStride] = 0;
        }
    }
    int64_t start = now();
    if (!rc) rc = render(f, dst);
    int64_t elapsed = now() - start;
    int release = AHardwareBuffer_unlock(test.target, nullptr);
    if (release) return release;
    if (rc) return rc;
    AHardwareBuffer_Planes read{};
    rc = AHardwareBuffer_lockPlanes(test.target, kRead, -1, nullptr, &read);
    if (rc) return rc;
    rc = check(test, read);
    release = AHardwareBuffer_unlock(test.target, nullptr);
    if (release) return release;
    if (rc) return rc;
    test.last = f.timestampNs;
    test.sequence = f.sequence;
    test.completed++;
    test.totalNs += elapsed;
    test.maxNs = std::max(test.maxNs, elapsed);
    return 0;
}

int run(const char *path) {
    AHardwareBuffer_Desc desc{};
    desc.width = kPreviewWidth;
    desc.height = kPreviewHeight;
    desc.layers = 1;
    desc.format = AHARDWAREBUFFER_FORMAT_Y8Cb8Cr8_420;
    desc.usage = kRead | kWrite | AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE;
    AHardwareBuffer *raw = nullptr;
    int rc = AHardwareBuffer_allocate(&desc, &raw);
    if (rc) {
        fprintf(stderr, "allocate %d\n", rc);
        return rc;
    }
    std::unique_ptr<AHardwareBuffer, decltype(&AHardwareBuffer_release)> buffer(
        raw, AHardwareBuffer_release);
    Test test{};
    test.target = buffer.get();
    test.previous.resize(kPreviewWidth * kPreviewHeight);
    Rear capture;
    rc = capture.start(path);
    if (rc) {
        fprintf(stderr, "open CAMSS %d\n", rc);
        return rc;
    }
    for (unsigned i = 0; i < kFrames; ++i) {
        rc = capture.next(process, &test);
        if (rc) {
            fprintf(stderr, "frame %u status=%d\n", i, rc);
            return rc;
        }
    }
    rc = capture.stop();
    if (rc) return rc;
    printf("frames=%u fps=%.2f renderMeanMs=%.3f maxMs=%.3f yRange=%u..%u changed=%.3f%%\n",
           test.completed, (test.completed - 1) * 1e9 / (test.last - test.first),
           test.totalNs / (1e6 * test.completed), test.maxNs / 1e6, test.minY, test.maxY,
           100.0 * test.changed / ((test.completed - 1) * kPreviewWidth * kPreviewHeight));
    return test.minY < test.maxY ? 0 : -ENODATA;
}

int fdCount() {
    DIR *dir = opendir("/proc/self/fd");
    if (!dir) return -errno;
    int n = 0;
    while (readdir(dir)) n++;
    closedir(dir);
    return n - 2;
}
}  // namespace

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int baseline = -1;
    for (int i = 0; i < 3; ++i) {
        int status = run(argv[1]);
        if (status) {
            fprintf(stderr, "cycle %d: %s (%d)\n", i, strerror(-status), status);
            return 1;
        }
        int n = fdCount();
        printf("cycle=%d fd=%d\n", i, n);
        if (!i) baseline = n;
        if (n < 0 || n != baseline) return 1;
    }
    puts("REAR_AHB_YUV420_PASS");
    return 0;
}
