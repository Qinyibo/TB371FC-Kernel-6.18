// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <android-base/unique_fd.h>
#include <condition_variable>
#include <deque>
#include <mutex>
#include <optional>
#include <thread>

#include "hwl_types.h"
#include "Rear.h"

namespace tb371fc {
namespace hal = android::google_camera_hal;

// One HWL pipeline for one framework-managed stream. Capture and all callbacks
// are serialized by a single worker. The session owns buffer imports until
// their results have been delivered. Call flush before removing those imports.
class RearPipeline final {
  public:
    static constexpr unsigned kDepth = 4;
    static constexpr uint32_t kCamera = 0;
    static constexpr uint32_t kPipeline = 0;
    static int negotiate(const hal::StreamConfiguration &, hal::HalStream &);
    int open(const char *media, int32_t streamId, hal::HwlPipelineCallback callbacks);
    int submit(std::vector<hal::HwlPipelineRequest> requests);
    int flush();
    ~RearPipeline();

  private:
    using Fd = android::base::unique_fd;
    struct Job {
        uint32_t number;
        int64_t accepted;
        int64_t exposureNs;
        hal::StreamBuffer buffer;
        Fd fence;
    };
    struct Output {
        Job &job;
        int64_t earliest, exposure, duration, skew, timestamp;
    };
    static int writeFrame(void *, const Frame &);
    int capture(Job &, std::unique_ptr<hal::HalCameraMetadata> &metadata, int64_t &ts);
    void complete(Job &, int status, int64_t timestamp,
                  std::unique_ptr<hal::HalCameraMetadata>);
    void run();

    std::string media_;
    int32_t streamId_ = -1;
    hal::HwlPipelineCallback callbacks_;
    std::mutex lock_;
    std::condition_variable changed_;
    std::deque<Job> queue_;
    std::optional<uint32_t> lastNumber_;
    std::optional<int64_t> lastExposureNs_;
    bool flushing_ = false, closing_ = false;
    buffer_handle_t active_ = nullptr;
    int stopStatus_ = 0;
    Fd interrupt_;
    std::thread worker_;
    Rear camera_;
    bool streaming_ = false;
    Timing timing_{};
};
}  // namespace tb371fc
