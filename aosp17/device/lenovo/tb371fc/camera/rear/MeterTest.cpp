// SPDX-License-Identifier: Apache-2.0
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstring>

#include "Rear.h"

using namespace tb371fc;
namespace {

struct Meter {
    unsigned frames = 0, seq = 0;
    int64_t first = 0, last = 0;
    uint64_t sum = 0, squares = 0, samples = 0, clipped = 0;
};

int sample(void *ctx, const Frame &f) {
    auto &m = *static_cast<Meter *>(ctx);
    if (f.stride < kPackedRow || f.bytes < (kHeight - 1ULL) * f.stride + kPackedRow) return -EINVAL;
    if (f.timestampNs <= m.last || (m.frames && f.sequence != m.seq + 1)) return -EIO;
    if (m.frames == 8) m.first = f.timestampNs;
    m.seq = f.sequence;
    m.last = f.timestampNs;
    ++m.frames;
    // Exclude queued buffers and the sensor's control latency from level statistics.
    if (m.frames <= 8) return 0;
    for (unsigned row = kHeight / 4; row < 3 * kHeight / 4; row += 16) {
        for (unsigned col = kWidth / 4; col < 3 * kWidth / 4; col += 32) {
            for (int j = 0; j < 2; ++j) {
                const auto *p = f.data + size_t(row + j) * f.stride + col / 4 * 5;
                for (unsigned i = 0; i < 4; ++i) {
                    unsigned x = 4 * p[i] + ((p[4] >> (2 * i)) & 3);
                    m.sum += x;
                    m.squares += x * x;
                    ++m.samples;
                    m.clipped += x == 1023;
                }
            }
        }
    }
    return 0;
}

int measure(Rear &camera, Exposure requested, unsigned frames, int expectedVts) {
    int rc = camera.setExposure(requested);
    if (rc) return rc;
    Meter m;
    for (unsigned i = 0; i < frames; ++i) {
        rc = camera.next(sample, &m);
        if (rc) return rc;
    }
    Exposure actual;
    rc = camera.exposure(actual);
    if (rc) return rc;
    if (actual.lines != requested.lines || actual.gain != requested.gain) return -ERANGE;
    Timing t;
    rc = camera.timing(t);
    if (rc) return rc;
    double fps = (m.frames - 9) * 1e9 / (m.last - m.first);
    printf("hts=%d vts=%d inferredPixelRate=%.0f ", t.linePixels, t.frameLines,
           fps * t.linePixels * t.frameLines);
    double mean = double(m.sum) / m.samples;
    printf("lines=%d gain=%d frames=%u last=%u fps=%.3f mean=%.3f stddev=%.3f clipped=%.4f%%\n",
           actual.lines, actual.gain, m.frames, m.seq, fps, mean,
           sqrt(double(m.squares) / m.samples - mean * mean), 100. * m.clipped / m.samples);
    if (t.frameLines != expectedVts ||
        std::abs(fps * t.linePixels * t.frameLines - t.pixelRate) > 0.01 * t.pixelRate) {
        return -EPROTO;
    }
    return 0;
}

int run(const char *path) {
    Rear camera;
    int rc = camera.start(path);
    if (rc) return rc;
    Timing t;
    rc = camera.timing(t);
    if (rc) return rc;
    Exposure initial;
    rc = camera.exposure(initial);
    if (rc) return rc;
    printf("timing pixels=%d lines=%d pixelRate=%lld nominalFps=%.3f initial=%d/%d\n", t.linePixels,
           t.frameLines, (long long)t.pixelRate, double(t.pixelRate) / t.linePixels / t.frameLines,
           initial.lines, initial.gain);
    if (initial.lines != 976 || initial.gain != 32 || t.frameLines != 2530) return -ERANGE;
    rc = measure(camera, initial, 60, t.frameLines);
    if (!rc) rc = measure(camera, {1952, 32}, 24, t.frameLines);
    if (!rc) rc = measure(camera, {1952, 128}, 24, t.frameLines);
    int restore = camera.setExposure(initial);
    if (restore) {
        fprintf(stderr, "restore failed: %d\n", restore);
        return restore;
    }
    if (rc) return rc;
    rc = measure(camera, initial, 24, t.frameLines);
    if (rc) return rc;
    rc = camera.setFrameLines(t.frameLines + 506);
    if (!rc) rc = measure(camera, initial, 40, t.frameLines + 506);
    restore = camera.setFrameLines(t.frameLines);
    if (restore) {
        fprintf(stderr, "frame length restore failed: %d\n", restore);
        return restore;
    }
    if (rc) return rc;
    rc = measure(camera, initial, 40, t.frameLines);
    if (rc) return rc;
    Timing finalTiming;
    rc = camera.timing(finalTiming);
    if (rc) return rc;
    if (finalTiming.frameLines != t.frameLines) return -EPROTO;
    return camera.stop();
}
}  // namespace

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int rc = run(argv[1]);
    if (rc) fprintf(stderr, "meter error %d: %s\n", rc, strerror(-rc));
    if (!rc) puts("REAR_CONTROL_TIMING_PASS");
    return rc != 0;
}
