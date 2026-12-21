// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <cerrno>
#include <cstdint>
#include <ctime>
#include "TorchController.h"
namespace tb371fc::camera {

// Only a rear still that explicitly requests flash may use the session lamp.
// This is the existing, capped torch output. Do not touch flash/strobe controls.
class StillLight final {
 public:
    explicit StillLight(TorchController* lamp) : lamp_(lamp) {}
    StillLight(const StillLight&) = delete;
    StillLight& operator=(const StillLight&) = delete;
    ~StillLight() { if (held_) finish(); }
    static bool requested(bool rear, bool photo, bool cancel, bool always,
                          bool automatic, bool needsLight, bool single) {
        return rear && photo && !cancel && (always || (automatic ? needsLight : single));
    }
    static int64_t now() {
        timespec ts{};
        if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) return 0;
        return int64_t(ts.tv_sec) * 1000000000LL + ts.tv_nsec;
    }
    int start() {
        if (held_ || !lamp_) return -EINVAL;
        held_ = true;
        const int rc = lamp_->stillLight(true);
        if (rc) return rc;
        startNs_ = now();
        return startNs_ > 0 ? 0 : -EIO;
    }
    int timeoutMs() const {
        const auto deadline = startNs_ + 500000000LL;
        const auto t = now();
        if (t <= 0 || t >= deadline) return 0;
        return int((deadline - t + 999999LL) / 1000000LL);
    }
    bool accept(int64_t eof, bool good) {
        if (!held_ || !startNs_ || !good || eof <= startNs_ || eof <= lastNs_ ||
            eof > now() || timeoutMs() == 0) return false;
        // CAMSS stamps at frame completion. Drop old queued images and two
        // frame boundaries for rolling exposure and sensor readout overlap.
        lastNs_ = eof;
        return ++boundaries_ >= 3;
    }
    int finish() {
        if (!held_) return 0;
        const int rc = lamp_->stillLight(false);
        if (!rc) held_ = false;
        return rc;
    }
    unsigned boundaries() const { return boundaries_; }
 private:
    TorchController* lamp_;
    int64_t startNs_ = 0;
    int64_t lastNs_ = 0;
    unsigned boundaries_ = 0;
    bool held_ = false;
};
}  // namespace tb371fc::camera
