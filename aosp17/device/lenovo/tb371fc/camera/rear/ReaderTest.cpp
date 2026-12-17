// SPDX-License-Identifier: Apache-2.0
// Diagnostic producer for AImageReader. Camera HALs instead use the buffers
// supplied with capture requests. No image data leaves this process.
#include <media/NdkImageReader.h>
#include <system/window.h>
#include <poll.h>
#include <dirent.h>
#include <cerrno>
#include <cstdio>
#include <memory>

#include <ui/GraphicBufferMapper.h>
#include <vector>
#include "Mapper.h"

using namespace tb371fc;

namespace {
constexpr int kWidthY = kPreviewWidth, kHeightY = kPreviewHeight;
constexpr unsigned kFrames = 30;
struct Session {
    AImageReader *reader = nullptr;
    ANativeWindow *window = nullptr;
    int64_t timestamp = 0;
    unsigned sequence = 0, complete = 0;
    uint64_t previousY = 0;
    std::vector<uint8_t> reference = std::vector<uint8_t>(kWidthY * kHeightY * 3 / 2);
};

uint64_t digest(const Plane &plane, int width, int height) {
    uint64_t value = 14695981039346656037ULL;
    for (int y = 0; y < height; ++y) {
        const auto *line = plane.data + y * plane.rowStride;
        for (int x = 0; x < width; ++x)
            value = (value ^ line[x * plane.pixelStride]) * 1099511628211ULL;
    }
    return value;
}

int receive(Session &s, const Frame &frame, uint64_t bufferId,
            const uint64_t (&expected)[3]) {
    AImage *image = nullptr;
    int rc = AImageReader_acquireNextImage(s.reader, &image);
    if (rc) return rc;
    std::unique_ptr<AImage, decltype(&AImage_delete)> release(image, AImage_delete);
    AHardwareBuffer *buffer = nullptr;
    uint64_t consumedId;
    if (AImage_getHardwareBuffer(image, &buffer) || !buffer ||
        AHardwareBuffer_getId(buffer, &consumedId) || consumedId != bufferId)
        return -EPROTO;
    int32_t w, h, format, count;
    int64_t ns;
    AImageCropRect crop{};
    if (AImage_getFormat(image, &format) || AImage_getTimestamp(image, &ns) ||
        AImage_getWidth(image, &w) || AImage_getHeight(image, &h) ||
        AImage_getNumberOfPlanes(image, &count) || AImage_getCropRect(image, &crop))
        return -EIO;
    if (w != kWidthY || h != kHeightY || format != AIMAGE_FORMAT_YUV_420_888 ||
        count != 3 || crop.left || crop.top || crop.right != w || crop.bottom != h ||
        ns != frame.timestampNs) return -EPROTO;
    for (int i = 0; i < count; ++i) {
        int32_t row, step;
        uint8_t *data = nullptr;
        int bytes;
        if (AImage_getPlaneRowStride(image, i, &row) ||
            AImage_getPlanePixelStride(image, i, &step) ||
            AImage_getPlaneData(image, i, &data, &bytes)) return -EIO;
        int width = w >> (i != 0), height = h >> (i != 0);
        if (!data || step <= 0 || row <= 0 || int64_t(width - 1) * step >= row ||
            int64_t(height - 1) * row + int64_t(width - 1) * step >= bytes)
            return -EMSGSIZE;
        if (digest({data, uint32_t(row), uint32_t(step)}, width, height) != expected[i])
            return -EBADMSG;
        if (!s.complete) printf("AImage plane=%d row=%d step=%d span=%d\n", i, row, step, bytes);
    }
    if (s.complete && expected[0] == s.previousY) return -ENODATA;
    s.previousY = expected[0];
    s.timestamp = ns;
    s.sequence = frame.sequence;
    ++s.complete;
    return 0;
}

int submit(void *ctx, const Frame &frame) {
    auto &s = *static_cast<Session *>(ctx);
    if (frame.timestampNs <= s.timestamp || (s.complete && frame.sequence != s.sequence + 1))
        return -EILSEQ;
    int rc = ANativeWindow_setBuffersTimestamp(s.window, frame.timestampNs);
    if (rc) return rc;
    int fence = -1;
    ANativeWindowBuffer *slot = nullptr;
    rc = ANativeWindow_dequeueBuffer(s.window, &slot, &fence);
    if (rc) return rc;
    auto cancel = [&](int error) {
        int status = ANativeWindow_cancelBuffer(s.window, slot, fence);
        if (status) fprintf(stderr, "cancel failed: %d\n", status);
        return error;
    };
    if (fence >= 0) {
        pollfd ready{fence, POLLIN, 0};
        int signaled = poll(&ready, 1, 1000);
        if (signaled < 0) return cancel(-errno);
        if (!signaled) return cancel(-ETIMEDOUT);
        if (ready.revents != POLLIN) return cancel(-EIO);
        int closed = close(fence);
        fence = -1;
        if (closed) return cancel(-errno);
    }
    auto *buffer = ANativeWindowBuffer_getHardwareBuffer(slot);
    if (!buffer) return cancel(-EINVAL);
    uint64_t bufferId;
    rc = AHardwareBuffer_getId(buffer, &bufferId);
    if (rc) return cancel(rc);
    auto &mapper = android::GraphicBufferMapper::get();
    buffer_handle_t imported = nullptr;
    rc = mapper.importBufferNoValidate(AHardwareBuffer_getNativeHandle(buffer), &imported);
    if (rc) return cancel(rc);
    android::base::unique_fd release;
    rc = writeImported(frame, imported, release);
    fence = release.release();
    int freed = mapper.freeBuffer(imported);
    if (freed) return cancel(freed);
    if (rc) return cancel(rc);

    // Compute the expected per-plane contents independently of the mapper layout.
    auto *base = s.reference.data();
    constexpr int ySize = kWidthY * kHeightY;
    const Plane reference[] = {
        {base, kWidthY, 1},
        {base + ySize, kWidthY / 2, 1},
        {base + ySize + ySize / 4, kWidthY / 2, 1},
    };
    rc = render(frame, reference);
    if (rc) return cancel(rc);
    uint64_t expected[3];
    for (int i = 0; i < 3; ++i)
        expected[i] = digest(reference[i], kWidthY >> (i != 0), kHeightY >> (i != 0));
    rc = ANativeWindow_queueBuffer(s.window, slot, fence);
    if (rc) {
        fence = -1; // queueBuffer consumes the descriptor, even on error.
        return cancel(rc);
    }
    return receive(s, frame, bufferId, expected);
}

int stream(const char *path, Session &s) {
    int rc = ANativeWindow_setUsage(s.window, AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN);
    if (rc) return rc;
    Rear camera;
    rc = camera.start(path);
    if (rc) return rc;
    for (unsigned n = 0; !rc && n < kFrames; ++n)
        rc = camera.next(submit, &s);
    int stopped = camera.stop();
    if (stopped) return stopped;
    if (rc) return rc;
    AImage *extra = nullptr;
    rc = AImageReader_acquireNextImage(s.reader, &extra);
    if (extra) AImage_delete(extra);
    if (rc != AMEDIA_IMGREADER_NO_BUFFER_AVAILABLE || s.complete != kFrames)
        return -EPROTO;
    printf("consumer frames=%u lastSeq=%u lastNs=%lld\n", s.complete, s.sequence,
           (long long)s.timestamp);
    return 0;
}

int cycle(const char *path) {
    Session s;
    int rc = AImageReader_newWithUsage(kWidthY, kHeightY, AIMAGE_FORMAT_YUV_420_888,
                                        AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN, 3, &s.reader);
    if (rc) return rc;
    std::unique_ptr<AImageReader, decltype(&AImageReader_delete)> closeReader(
        s.reader, AImageReader_delete);
    rc = AImageReader_getWindow(s.reader, &s.window);
    if (rc) return rc;
    rc = native_window_api_connect(s.window, NATIVE_WINDOW_API_CAMERA);
    if (rc) return rc;
    rc = stream(path, s);
    int done = native_window_api_disconnect(s.window, NATIVE_WINDOW_API_CAMERA);
    return done ? done : rc;
}
}  // namespace

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int baseline = -1;
    for (int i = 0; i < 3; ++i) {
        int rc = cycle(argv[1]);
        if (rc) {
            fprintf(stderr, "ImageReader cycle %d failed: %d\n", i, rc);
            return 1;
        }
        DIR *dir = opendir("/proc/self/fd");
        if (!dir) return 1;
        int open = 0;
        errno = 0;
        while (readdir(dir)) ++open;
        int err = errno;
        if (closedir(dir) || err) return 1;
        printf("cycle=%d descriptors=%d\n", i, open - 3);
        if (i == 0) baseline = open;
        if (open != baseline) return 1;
    }
    puts("REAR_MAPPER_IMAGE_READER_PASS");
    return 0;
}
