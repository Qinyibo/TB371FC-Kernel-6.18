// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <cstddef>
#include <cstdint>

namespace tb371fc {

struct Exposure {
    int lines;
    int gain;
};
struct Timing {
    int linePixels;
    int frameLines;
    int64_t pixelRate;
};

struct Frame {
    const uint8_t *data;
    size_t bytes;
    uint32_t stride;
    uint32_t sequence;
    int64_t timestampNs;
};

struct Plane {
    uint8_t *data;
    uint32_t rowStride;
    uint32_t pixelStride;
};

constexpr unsigned kWidth = 3264, kHeight = 2448;
constexpr unsigned kPackedRow = kWidth / 4 * 5;
constexpr unsigned kPreviewWidth = kWidth / 4, kPreviewHeight = kHeight / 4;

// Input is packed GRBG10. Output planes are in Y, Cb, Cr order.
int render(const Frame &frame, const Plane (&planes)[3]);

// Single-owner streaming session. A frame is borrowed until its callback returns.
// Errors are negative errno values. The media graph is exclusive to this session.
class Rear {
  public:
    Rear() = default;
    ~Rear();
    Rear(const Rear &) = delete;
    Rear &operator=(const Rear &) = delete;
    int start(const char *mediaPath);
    using Consumer = int (*)(void *, const Frame &);
    int next(Consumer consume, void *context, int interruptFd = -1);
    int setFrameLines(int lines);
    int timing(Timing &t) const;
    int exposure(Exposure &values) const;
    int setExposure(Exposure requested);
    int stop();

  private:
    struct Buffer {
        void *address;
        size_t length;
    };
    Buffer slots_[4]{};
    uint32_t stride_ = 0;
    uint32_t count_ = 0;
    int sensor_ = -1;
    int video_ = -1;
    bool running_ = false;
};

}  // namespace tb371fc
