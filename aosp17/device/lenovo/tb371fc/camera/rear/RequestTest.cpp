// SPDX-License-Identifier: Apache-2.0
// Exercise the same request and result types as AOSP RealtimeProcessBlock.
// No camera service registration or image export.
#include "RearPipeline.h"

#include <android/hardware_buffer.h>
#include <dirent.h>
#include <fcntl.h>
#include <poll.h>
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <sys/ioctl.h>
#include <ui/GraphicBufferMapper.h>
#include <vndk/hardware_buffer.h>

#include <array>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>

#include "hal_camera_metadata.h"

using namespace tb371fc;
using android::base::unique_fd;
using namespace std::chrono_literals;

namespace {
constexpr int kStream = 7;
constexpr int64_t kShort = 12845882, kLong = 25691765;

void check(bool ok, const char *what) {
    if (!ok) {
        fprintf(stderr, "request test failed: %s\n", what);
        std::exit(1);
    }
}

struct Target {
    AHardwareBuffer *buffer = nullptr;
    buffer_handle_t mapped = nullptr;
    uint64_t id = 0;
    void allocate() {
        AHardwareBuffer_Desc desc{};
        desc.width = kPreviewWidth;
        desc.height = kPreviewHeight;
        desc.layers = 1;
        desc.format = AHARDWAREBUFFER_FORMAT_Y8Cb8Cr8_420;
        desc.usage = AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN | AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN;
        check(!AHardwareBuffer_allocate(&desc, &buffer), "AHB allocate");
        check(!AHardwareBuffer_getId(buffer, &id), "AHB ID");
        auto &mapper = android::GraphicBufferMapper::get();
        check(!mapper.importBufferNoValidate(AHardwareBuffer_getNativeHandle(buffer), &mapped),
              "buffer import");
    }
    void release() {
        check(!android::GraphicBufferMapper::get().freeBuffer(mapped), "buffer free");
        AHardwareBuffer_release(buffer);
    }
    uint64_t checkPixels() {
        AHardwareBuffer_Planes planes{};
        check(!AHardwareBuffer_lockPlanes(buffer, AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN,
                                           -1, nullptr, &planes), "result lock");
        check(planes.planeCount == 3, "plane count");
        uint64_t hash = 14695981039346656037ULL;
        for (unsigned i = 0; i < 3; ++i) {
            const auto &p = planes.planes[i];
            for (unsigned y = 0; y < (kPreviewHeight >> (i != 0)); ++y) {
                auto *row = static_cast<uint8_t *>(p.data) + y * p.rowStride;
                for (unsigned x = 0; x < (kPreviewWidth >> (i != 0)); ++x) {
                    auto value = row[x * p.pixelStride];
                    check(value >= 16 && value <= (i ? 240 : 235), "YUV range");
                    hash = (hash ^ value) * 1099511628211ULL;
                }
            }
        }
        check(!AHardwareBuffer_unlock(buffer, nullptr), "AHB unlock");
        return hash;
    }
};

unique_fd syncFile() {
    unique_fd heap(open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC));
    check(heap.get() >= 0, "system heap");
    dma_heap_allocation_data request{};
    request.len = 16384;
    request.fd_flags = O_CLOEXEC | O_RDWR;
    check(!ioctl(heap.get(), DMA_HEAP_IOCTL_ALLOC, &request), "DMA heap allocation");
    unique_fd dmabuf(request.fd);
    dma_buf_export_sync_file exportFd{DMA_BUF_SYNC_RW, -1};
    check(!ioctl(dmabuf.get(), DMA_BUF_IOCTL_EXPORT_SYNC_FILE, &exportFd), "export sync file");
    return unique_fd(exportFd.fd);
}

int64_t getTag(const hal::HalCameraMetadata &metadata, uint32_t tag) {
    camera_metadata_ro_entry e{};
    check(!metadata.Get(tag, &e) && e.count == 1 && e.type == TYPE_INT64, "expected int64 tag");
    return e.data.i64[0];
}

struct Test {
    std::array<Target, RearPipeline::kDepth> targets;
    std::mutex lock;
    std::condition_variable done;
    unsigned completed = 0, errors = 0, shutters = 0;
    uint64_t previous = 0;
    int64_t shutter = 0, priorTs = 0;
    bool error = false;
    uint32_t first = 100;
    RearPipeline *pipeline = nullptr;

    void notify(uint32_t pipeline, const hal::NotifyMessage &message) {
        std::lock_guard guard(lock);
        check(pipeline == RearPipeline::kPipeline && !shutter && !error, "notify state");
        if (const auto *s = std::get_if<hal::ShutterMessage>(&message)) {
            check(s->frame_number == first + completed && s->timestamp_ns > uint64_t(priorTs),
                  "shutter order");
            shutter = s->timestamp_ns;
            ++shutters;
        } else {
            const auto &e = std::get<hal::ErrorMessage>(message);
            check(e.frame_number == first + completed && e.error_code == hal::ErrorCode::kErrorRequest,
                  "error order");
            error = true;
        }
    }
    void result(std::unique_ptr<hal::HwlPipelineResult> r) {
        std::lock_guard guard(lock);
        check(r && r->camera_id == RearPipeline::kCamera && r->pipeline_id == RearPipeline::kPipeline &&
              r->frame_number == first + completed && r->output_buffers.size() == 1, "result order");
        auto &target = targets[completed % targets.size()];
        const auto &b = r->output_buffers[0];
        check(!b.acquire_fence && b.stream_id == kStream && b.buffer_id == target.id &&
              b.buffer == target.mapped, "result handle");
        if (b.release_fence) {
            check(b.release_fence->numFds == 1 && !b.release_fence->numInts, "fence shape");
            unique_fd release(b.release_fence->data[0]);
            pollfd p{release.get(), POLLIN, 0};
            check(poll(&p, 1, 1000) == 1 && p.revents == POLLIN, "returned sync file");
        }
        if (error) {
            check(!r->result_metadata && !r->partial_result && b.status == hal::BufferStatus::kError,
                  "cancel status");
            ++errors;
        } else {
            check(shutter && r->partial_result == 1 && r->result_metadata &&
                  b.status == hal::BufferStatus::kOk, "complete result");
            auto &m = *r->result_metadata;
            check(getTag(m, ANDROID_SENSOR_TIMESTAMP) == shutter, "shutter mismatch");
            auto exposure = getTag(m, ANDROID_SENSOR_EXPOSURE_TIME);
            auto expected = (completed / 12) % 2 ? kLong : kShort;
            check(std::abs(exposure - expected) < 7000, "exposure readback");
            auto duration = getTag(m, ANDROID_SENSOR_FRAME_DURATION);
            check(duration > 33000000 && duration < 34000000, "frame duration");
            check(getTag(m, ANDROID_SENSOR_ROLLING_SHUTTER_SKEW) < duration, "skew");
            auto current = target.checkPixels();
            check(current != previous, "unchanged YUV");
            previous = current;
            if (completed % 12 == 0)
                printf("frame=%u shutter=%lld exposure=%lld period=%lld\n", r->frame_number,
                       (long long)shutter, (long long)exposure, (long long)duration);
            priorTs = shutter;
        }
        shutter = 0;
        error = false;
        ++completed;
        if (completed == 4) batch(*pipeline, completed);
        done.notify_one();
    }
    hal::HwlPipelineRequest request(unsigned index, bool settings) {
        hal::HwlPipelineRequest r{};
        r.frame_number = first + index;
        r.pipeline_id = RearPipeline::kPipeline;
        auto &target = targets[index % targets.size()];
        hal::StreamBuffer b{};
        b.stream_id = kStream;
        b.buffer_id = target.id;
        b.buffer = target.mapped;
        r.output_buffers.push_back(b);
        if (settings) {
            auto ns = (index / 12) % 2 ? kLong : kShort;
            uint8_t ae = ANDROID_CONTROL_AE_MODE_OFF;
            r.settings = hal::HalCameraMetadata::Create(2, 8);
            check(r.settings && !r.settings->Set(ANDROID_CONTROL_AE_MODE, &ae, 1) &&
                  !r.settings->Set(ANDROID_SENSOR_EXPOSURE_TIME, &ns, 1), "settings");
        }
        return r;
    }
    void batch(RearPipeline &pipeline, unsigned start) {
        auto fd = syncFile();
        NATIVE_HANDLE_DECLARE_STORAGE(storage, 1, 0);
        auto *handle = native_handle_init(storage, 1, 0);
        handle->data[0] = fd.get();
        std::vector<hal::HwlPipelineRequest> requests;
        for (unsigned i = 0; i < targets.size(); i++) {
            auto r = request(start + i, i == 0);
            r.output_buffers[0].acquire_fence = handle;
            requests.push_back(std::move(r));
        }
        check(!pipeline.submit(std::move(requests)), "batch submit");
        // Drop the original sync file immediately, like the caller after Binder returns.
    }
};

int countFds() {
    DIR *d = opendir("/proc/self/fd");
    check(d, "fd count");
    int count = 0;
    errno = 0;
    while (readdir(d)) ++count;
    check(!errno && !closedir(d), "fd read");
    return count - 3;
}

void run(const char *media) {
    Test t;
    for (auto &target : t.targets) target.allocate();
    {
        RearPipeline pipe;
        t.pipeline = &pipe;
        hal::HwlPipelineCallback cb{};
        cb.notify = [&](auto id, const auto &msg) { t.notify(id, msg); };
        cb.process_pipeline_result = [&](auto result) { t.result(std::move(result)); };
        check(!pipe.open(media, kStream, std::move(cb)), "open");
        std::vector<hal::HwlPipelineRequest> bad;
        bad.push_back(t.request(0, false));
        check(pipe.submit(std::move(bad)) == -EINVAL, "missing first settings");
        bad.clear();
        bad.push_back(t.request(0, true));
        bad.push_back(t.request(0, true));
        check(pipe.submit(std::move(bad)) == -EINVAL, "reject duplicate frame atomically");
        bad.clear();
        bad.push_back(t.request(0, true));
        bad.push_back(t.request(1, true));
        bad[1].output_buffers = bad[0].output_buffers;
        check(pipe.submit(std::move(bad)) == -EBUSY, "reject reused in-flight buffer");
        for (unsigned start = 0; start < 52; start += 4) {
            if (start == 4) continue;  // queued from the result callback
            t.batch(pipe, start);
            if (start == 32) {
                check(!pipe.flush(), "active flush");
                std::lock_guard lock(t.lock);
                check(t.completed == 36 && t.errors > 0, "drain canceled requests");
                continue;
            }
            std::unique_lock guard(t.lock);
            check(t.done.wait_for(guard, 3s, [&] { return t.completed == (start ? start + 4 : 8); }), "callback timeout");
            check(start < 32 ? !t.errors : (t.errors > 0 && t.errors <= 4), "unexpected request error");
        }
        check(!pipe.flush(), "final flush");
        check(t.completed == 52 && t.shutters + t.errors == 52 && t.shutters >= 48 && t.errors > 0, "result accounting");
        printf("results=%u shutter=%u canceled=%u\n", t.completed, t.shutters, t.errors);
    }
    for (auto &target : t.targets) target.release();
}
}  // namespace

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    hal::StreamConfiguration c{};
    hal::Stream s{};
    s.id = kStream;
    s.width = kPreviewWidth;
    s.height = kPreviewHeight;
    s.format = HAL_PIXEL_FORMAT_YCBCR_420_888;
    c.streams.push_back(s);
    hal::HalStream out;
    check(!RearPipeline::negotiate(c, out) && out.max_buffers == 4 && out.id == kStream,
          "stream configuration");
    c.streams[0].usage = AHARDWAREBUFFER_USAGE_PROTECTED_CONTENT;
    check(RearPipeline::negotiate(c, out) == -EINVAL, "reject protected CPU buffers");
    int baseline = 0;
    for (int n = 0; n < 3; ++n) {
        run(argv[1]);
        int count = countFds();
        if (!n) baseline = count;
        check(count == baseline, "descriptor leak");
        printf("cycle=%d fds=%d\n", n, count);
    }
    puts("REAR_HWL_REQUEST_PASS");
}
