// SPDX-License-Identifier: Apache-2.0
#include "RearPipeline.h"

#include <android/hardware_buffer.h>
#include <algorithm>
#include <cerrno>
#include <fcntl.h>
#include <poll.h>
#include <sys/eventfd.h>
#include <time.h>

#include "Mapper.h"
#include "hal_camera_metadata.h"

namespace tb371fc {
namespace {
using hal::HalCameraMetadata;

int64_t linesToNs(int lines, const Timing &t) {
    return (int64_t(lines) * t.linePixels * 1000000000LL + t.pixelRate / 2) / t.pixelRate;
}

int64_t nowNs() {
    timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

int readSettings(const HalCameraMetadata &metadata, int64_t &exposure) {
    camera_metadata_ro_entry entry{};
    if (metadata.Get(ANDROID_CONTROL_AE_MODE, &entry) != 0 || entry.count != 1 ||
        entry.data.u8[0] != ANDROID_CONTROL_AE_MODE_OFF)
        return -EINVAL;
    if (metadata.Get(ANDROID_SENSOR_EXPOSURE_TIME, &entry) != 0 || entry.count != 1)
        return -EINVAL;
    exposure = entry.data.i64[0];
    // S5K4H7 full-resolution mode, 3580 line pixels, 2530 frame lines.
    constexpr Timing nominal{3580, 2530, 272000000};
    if (exposure < linesToNs(4, nominal) ||
        exposure > linesToNs(nominal.frameLines - 4, nominal)) return -ERANGE;
    return 0;
}
}  // namespace

int RearPipeline::negotiate(const hal::StreamConfiguration &config, hal::HalStream &out) {
    if (config.operation_mode != hal::StreamConfigurationMode::kNormal ||
        config.multi_resolution_input_image || config.streams.size() != 1)
        return -EINVAL;
    const auto &s = config.streams[0];
    if (s.id < 0 || s.stream_type != hal::StreamType::kOutput || s.is_physical_camera_stream ||
        s.rotation != hal::StreamRotation::kRotation0 || s.width != kPreviewWidth ||
        s.height != kPreviewHeight || s.intended_for_max_resolution_mode ||
        s.dynamic_profile != ANDROID_REQUEST_AVAILABLE_DYNAMIC_RANGE_PROFILES_MAP_STANDARD ||
        (s.usage & AHARDWAREBUFFER_USAGE_PROTECTED_CONTENT) ||
        s.format != HAL_PIXEL_FORMAT_YCBCR_420_888) return -EINVAL;
    out = {};
    out.id = s.id;
    out.override_format = s.format;
    out.override_data_space = s.data_space;
    out.producer_usage = AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN;
    out.max_buffers = kDepth;
    return 0;
}

int RearPipeline::open(const char *media, int32_t streamId, hal::HwlPipelineCallback callbacks) {
    if (!media || streamId < 0 || !callbacks.notify || !callbacks.process_pipeline_result)
        return -EINVAL;
    std::lock_guard hold(lock_);
    if (worker_.joinable()) return -EBUSY;
    interrupt_.reset(eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC));
    if (interrupt_.get() < 0) return -errno;
    callbacks_ = std::move(callbacks);
    media_ = media;
    streamId_ = streamId;
    worker_ = std::thread(&RearPipeline::run, this);
    return 0;
}

int RearPipeline::submit(std::vector<hal::HwlPipelineRequest> requests) {
    std::lock_guard hold(lock_);
    if (!worker_.joinable() || closing_) return -ENODEV;
    if (flushing_) return -EBUSY;
    if (requests.empty()) return -EINVAL;
    if (requests.size() > kDepth - queue_.size() - (active_ != nullptr)) return -EAGAIN;
    // Validate a batch before publishing any part of it to the capture thread.
    auto number = lastNumber_;
    auto exposure = lastExposureNs_;
    std::vector<Job> batch;
    for (const auto &request : requests) {
        if (request.pipeline_id != kPipeline || request.output_buffers.size() != 1 ||
            !request.input_buffers.empty() || !request.input_buffer_metadata.empty() ||
            !request.physical_camera_settings.empty() ||
            (number && int32_t(request.frame_number - *number) <= 0))
            return -EINVAL;
        if (request.settings) {
            int64_t ns;
            int rc = readSettings(*request.settings, ns);
            if (rc) return rc;
            exposure = ns;
        }
        if (!exposure) return -EINVAL;
        auto b = request.output_buffers[0];
        if (b.stream_id != streamId_ || !b.buffer || b.status != hal::BufferStatus::kOk ||
            b.release_fence) return -EINVAL;
        auto matches = [&](const Job &job) { return b.buffer == job.buffer.buffer; };
        if (active_ == b.buffer || std::any_of(queue_.begin(), queue_.end(), matches) ||
            std::any_of(batch.begin(), batch.end(), matches)) return -EBUSY;
        Fd fence;
        if (auto *h = b.acquire_fence) {
            if (h->numFds != 1 || h->numInts != 0) return -EINVAL;
            fence.reset(fcntl(h->data[0], F_DUPFD_CLOEXEC, 0));
            if (fence.get() < 0) return -errno;
            b.acquire_fence = nullptr;
        }
        number = request.frame_number;
        batch.push_back({*number, nowNs(), *exposure, b, std::move(fence)});
    }
    lastNumber_ = number;
    lastExposureNs_ = exposure;
    for (auto &job : batch) queue_.push_back(std::move(job));
    changed_.notify_one();
    return 0;
}

int RearPipeline::flush() {
    std::unique_lock hold(lock_);
    if (!worker_.joinable() || closing_) return -ENODEV;
    if (worker_.get_id() == std::this_thread::get_id()) return -EDEADLK;
    if (flushing_) return -EBUSY;
    if (eventfd_write(interrupt_.get(), 1)) return -errno;
    flushing_ = true;
    changed_.notify_one();
    changed_.wait(hold, [&] { return !flushing_; });
    return stopStatus_;
}

RearPipeline::~RearPipeline() {
    if (!worker_.joinable()) return;
    {
        std::lock_guard hold(lock_);
        closing_ = true;
        if (eventfd_write(interrupt_.get(), 1))
            perror("rear pipeline interrupt");
        changed_.notify_one();
    }
    worker_.join();
}

void RearPipeline::run() {
    std::unique_lock hold(lock_);
    for (;;) {
        changed_.wait(hold, [&] { return closing_ || flushing_ || !queue_.empty(); });
        if (queue_.empty()) {
            stopStatus_ = camera_.stop();
            streaming_ = false;
            if (closing_) {
                if (stopStatus_) fprintf(stderr, "rear stop: %d\n", stopStatus_);
                return;
            }
            eventfd_t count;
            if (eventfd_read(interrupt_.get(), &count)) stopStatus_ = -errno;
            flushing_ = false;
            changed_.notify_all();
            continue;
        }
        auto job = std::move(queue_.front());
        queue_.pop_front();
        active_ = job.buffer.buffer;
        bool cancel = flushing_ || closing_;
        hold.unlock();
        int64_t ts = 0;
        std::unique_ptr<HalCameraMetadata> result;
        int rc = cancel ? -ECANCELED : capture(job, result, ts);
        complete(job, rc, ts, std::move(result));
        hold.lock();
    }
}

int RearPipeline::writeFrame(void *ptr, const Frame &frame) {
    auto &out = *static_cast<Output *>(ptr);
    // CAMSS timestamps the write-master completion. Estimate the start of
    // integration for row zero using the measured row period. This is not a
    // hardware SOF timestamp and must not be advertised as REALTIME.
    int64_t timestamp = frame.timestampNs - out.skew - out.exposure;
    if (timestamp < out.earliest) return 0;
    out.timestamp = timestamp;
    return writeImported(frame, out.job.buffer.buffer, out.job.fence);
}

int RearPipeline::capture(Job &job, std::unique_ptr<HalCameraMetadata> &metadata, int64_t &ts) {
    if (job.fence.get() >= 0) {
        pollfd fds[] = {{interrupt_.get(), POLLIN, 0}, {job.fence.get(), POLLIN, 0}};
        int rc = poll(fds, 2, 1000);
        if (rc < 0) return -errno;
        if (!rc) return -ETIMEDOUT;
        if (fds[0].revents) return -ECANCELED;
        if (fds[1].revents != POLLIN) return -EIO;
        job.fence.reset();
    }
    if (!streaming_) {
        int rc = camera_.start(media_.c_str());
        if (!rc) rc = camera_.timing(timing_);
        if (rc) {
            int stopped = camera_.stop();
            return stopped ? stopped : rc;
        }
        streaming_ = true;
    }
    const Timing &t = timing_;
    const auto duration = linesToNs(t.frameLines, t);
    int lines = (job.exposureNs * t.pixelRate + t.linePixels * 500000000LL) /
                (t.linePixels * 1000000000LL);
    if (lines < 4 || lines > t.frameLines - 4) return -ERANGE;
    Exposure applied;
    int rc = camera_.exposure(applied);
    if (rc) return rc;
    int64_t earliest = job.accepted;
    if (applied.lines != lines || applied.gain != 32) {
        rc = camera_.setExposure({lines, 32});
        if (rc) return rc;
        rc = camera_.exposure(applied);
        if (rc) return rc;
        if (applied.lines != lines || applied.gain != 32) return -EIO;
        earliest = nowNs() + duration;
    }
    Output out{job, earliest, linesToNs(applied.lines, t), duration,
               linesToNs(kHeight - 1, t), 0};
    const auto deadline = nowNs() + 8 * duration;
    while (!out.timestamp) {
        if (nowNs() > deadline) return -ETIMEDOUT;
        rc = camera_.next(writeFrame, &out, interrupt_.get());
        if (rc) return rc;
    }
    ts = out.timestamp;
    metadata = HalCameraMetadata::Create(5, 32);
    if (!metadata) return -ENOMEM;
    const uint8_t manual = ANDROID_CONTROL_AE_MODE_OFF;
    if (metadata->Set(ANDROID_SENSOR_TIMESTAMP, &ts, 1) ||
        metadata->Set(ANDROID_SENSOR_EXPOSURE_TIME, &out.exposure, 1) ||
        metadata->Set(ANDROID_SENSOR_FRAME_DURATION, &out.duration, 1) ||
        metadata->Set(ANDROID_SENSOR_ROLLING_SHUTTER_SKEW, &out.skew, 1) ||
        metadata->Set(ANDROID_CONTROL_AE_MODE, &manual, 1)) return -EIO;
    return 0;
}

void RearPipeline::complete(Job &job, int status, int64_t ts,
                            std::unique_ptr<HalCameraMetadata> metadata) {
    auto result = std::make_unique<hal::HwlPipelineResult>();
    result->camera_id = kCamera;
    result->pipeline_id = kPipeline;
    result->frame_number = job.number;
    if (!status) {
        hal::ShutterMessage shutter{};
        shutter.frame_number = job.number;
        shutter.timestamp_ns = ts;
        callbacks_.notify(kPipeline, shutter);
        result->partial_result = 1;
        result->result_metadata = std::move(metadata);
    } else {
        if (status != -ECANCELED)
            fprintf(stderr, "rear request %u: %d\n", job.number, status);
        callbacks_.notify(kPipeline, hal::ErrorMessage{job.number, -1, hal::ErrorCode::kErrorRequest});
        job.buffer.status = hal::BufferStatus::kError;
    }
    // The result adapter uses makeToAidl, which takes ownership of each
    // descriptor. The native_handle storage is borrowed for the callback.
    NATIVE_HANDLE_DECLARE_STORAGE(storage, 1, 0);
    if (job.fence.get() >= 0) {
        auto *handle = native_handle_init(storage, 1, 0);
        handle->data[0] = job.fence.release();
        job.buffer.release_fence = handle;
    }
    result->output_buffers.push_back(job.buffer);
    // A result callback may immediately submit another full batch, including
    // this same buffer. Give up the slot before transferring the result.
    // Flush still waits for this worker to finish the callback and stop CAMSS.
    {
        std::lock_guard hold(lock_);
        active_ = nullptr;
    }
    callbacks_.process_pipeline_result(std::move(result));
}
}  // namespace tb371fc
