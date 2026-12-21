// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <cerrno>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <functional>
#include <mutex>
#include <thread>
#include <utility>

namespace tb371fc::camera {

// One owner per rear lamp. Writes are synchronous. Do not enter the provider
// callback while the command is waiting for a return from cameraserver.
class TorchController final {
  public:
    enum class Mode { Unavailable, Off, On };
    using Notify = std::function<bool(Mode)>;
    using Read = std::function<int(int*)>;
    using Write = std::function<int(int)>;
    static constexpr int kDefault = 128;
    static constexpr int kMaximum = 255;

    TorchController(Read read, Write write)
        : read_(std::move(read)), write_(std::move(write)), thread_([this] { dispatch(); }) {}
    TorchController(const TorchController&) = delete;
    TorchController& operator=(const TorchController&) = delete;
    ~TorchController() {
        {
            std::lock_guard<std::mutex> g(lock_);
            stopping_ = true;
            queue_.clear();
        }
        changed_.notify_one();
        thread_.join();
    }

    void subscribe(Notify cb) {
        std::lock_guard<std::mutex> g(lock_);
        ++generation_;
        queue_.clear();
        notify_ = std::move(cb);
        if (notify_) {
            int level = 0;
            if (inUse_ || readLevel(&level)) publish(Mode::Unavailable);
            else if (level > 0) publish(Mode::On);
            // At registration the camera service assumes AVAILABLE_OFF.
        }
    }
    int setMode(bool on) {
        std::lock_guard<std::mutex> g(lock_);
        if (inUse_) return -EBUSY;
        if (!on) return apply(0);
        int old = 0;
        if (const int rc = readLevel(&old)) return rc;
        return apply(old ? old : kDefault);
    }
    int setStrength(int level) {
        if (level < 1 || level > kMaximum) return -EINVAL;
        std::lock_guard<std::mutex> g(lock_);
        if (inUse_) return -EBUSY;
        return apply(level);
    }
    int strength(int32_t* result) {
        if (!result) return -EINVAL;
        std::lock_guard<std::mutex> g(lock_);
        int current = 0;
        if (const int rc = readLevel(&current)) return rc;
        *result = current ? current : kDefault;
        return 0;
    }
    int beginCamera() {
        std::lock_guard<std::mutex> g(lock_);
        if (inUse_) return -EBUSY;
        int current = 0;
        if (const int rc = readLevel(&current)) return rc;
        if (current > 0) {
            if (const int rc = write_(0)) return rc;
        }
        inUse_ = true;
        publish(Mode::Unavailable);
        return 0;
    }
    // The camera session exclusively owns the LED until endCamera().
    // Do not publish AVAILABLE_ON to the independent quick-settings tile.
    int stillLight(bool enabled) {
        std::lock_guard<std::mutex> g(lock_);
        if (!inUse_) return -EBUSY;
        if (enabled) stillPending_ = true;
        const int rc = write_(enabled ? kMaximum : 0);
        if (rc) return rc;
        int value = 0;
        if (const int result = readLevel(&value)) return result;
        if (enabled != (value > 0)) return -EIO;
        stillPending_ = enabled;
        return 0;
    }
    void endCamera() {
        std::lock_guard<std::mutex> g(lock_);
        if (!inUse_) return;
        if (stillPending_) {
            if (write_(0) == 0) stillPending_ = false;
        }
        inUse_ = false;
        int current = 0;
        if (readLevel(&current)) publish(Mode::Unavailable);
        else publish(current ? Mode::On : Mode::Off);
    }

  private:
    int readLevel(int* level) {
        const int rc = read_(level);
        if (rc != 0) return rc;
        return (*level < 0 || *level > kMaximum) ? -EIO : 0;
    }
    int apply(int level) {
        if (const int rc = write_(level)) return rc;
        publish(level ? Mode::On : Mode::Off);
        return 0;
    }
    void publish(Mode mode) {
        if (!notify_ || stopping_) return;
        if (queue_.empty() || queue_.back() != mode) queue_.push_back(mode);
        changed_.notify_one();
    }
    void dispatch() {
        for (;;) {
            std::unique_lock<std::mutex> g(lock_);
            changed_.wait(g, [this] { return stopping_ || !queue_.empty(); });
            if (stopping_) return;
            auto cb = notify_;
            const auto seq = generation_;
            const Mode mode = queue_.front();
            queue_.pop_front();
            g.unlock();
            if (cb && !cb(mode)) {
                std::lock_guard<std::mutex> guard(lock_);
                if (generation_ == seq) {
                    notify_ = {};
                    queue_.clear();
                }
            }
        }
    }
    Read read_;
    Write write_;
    std::mutex lock_;
    std::condition_variable changed_;
    std::deque<Mode> queue_;
    Notify notify_;
    uint64_t generation_ = 0;
    bool stillPending_ = false;
    bool inUse_ = false;
    bool stopping_ = false;
    std::thread thread_;
};
}  // namespace tb371fc::camera
