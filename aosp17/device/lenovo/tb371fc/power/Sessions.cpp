// SPDX-License-Identifier: Apache-2.0
#include "Sessions.h"
#include <aidl/android/hardware/power/BnPowerHintSession.h>
#include <android/log.h>
#include <fmq/AidlMessageQueue.h>
#include <fmq/EventFlag.h>
#include <pthread.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <map>
#include <mutex>

namespace tb371fc {
namespace {
using namespace power;
using ndk::ScopedAStatus;
using Owner = std::pair<int32_t, int32_t>; // tgid, uid
using Clock = std::chrono::steady_clock;
using Message = ChannelMessage::ChannelMessageContents;
using Flag = ::android::hardware::EventFlag;
using Queue =
        ::android::AidlMessageQueue<ChannelMessage,
                                    aidl::android::hardware::common::fmq::SynchronizedReadWrite>;

constexpr char kVote[] = "ADPF_CPU";
constexpr char kLog[] = "TB371FC-ADPF";
constexpr auto kPulse = std::chrono::milliseconds(14); // two frames at 144 Hz
constexpr int kRead = 1, kWrite = 2, kStop = 4;

ScopedAStatus invalid(const char* reason) {
    return ScopedAStatus::fromExceptionCodeWithMessage(EX_ILLEGAL_ARGUMENT, reason);
}
ScopedAStatus failed(const char* reason) {
    __android_log_print(ANDROID_LOG_ERROR, kLog, "%s", reason);
    return ScopedAStatus::fromExceptionCodeWithMessage(EX_ILLEGAL_STATE, reason);
}

bool validThreads(const std::vector<int32_t>& tids) {
    return !tids.empty() && std::all_of(tids.begin(), tids.end(), [](int tid) { return tid > 0; });
}

struct Group {
    Owner owner;
    std::vector<int32_t> threads;
    int64_t target;
    bool paused = false;
    bool efficient = false;
    Clock::time_point until{};
    int64_t lastSample = 0;
};

// Feedback applies to the shared CPU4 frequency policy. Never change a client's
// scheduler parameters or reserve a minimum frequency for the life of a session.
struct Controller {
    explicit Controller(std::shared_ptr<PerfHints> backend) : hints(std::move(backend)) {}
    std::shared_ptr<PerfHints> hints;
    std::mutex lock;
    int32_t lastId = 0;
    std::map<int32_t, Group> groups;
    bool interactive = true;

    ScopedAStatus release(Group& g) {
        const auto now = Clock::now();
        if (g.until > now &&
            std::none_of(groups.begin(), groups.end(),
                         [now, &g](const auto& pair) {
                             return &pair.second != &g && pair.second.until > now;
                         }) &&
            !hints->end(kVote))
            return failed("ADPF_CPU: EndHint failed");
        g.until = {};
        return ScopedAStatus::ok();
    }

    ScopedAStatus pulse(Group& g) {
        if (!interactive || g.paused || g.efficient) return ScopedAStatus::ok();
        if (!hints->start(kVote, kPulse.count())) return failed("ADPF_CPU: DoHint failed");
        g.until = Clock::now() + kPulse;
        return ScopedAStatus::ok();
    }

    ScopedAStatus target(Group& g, int64_t duration) {
        if (duration <= 0) return invalid("non-positive target");
        if (g.target == duration) return ScopedAStatus::ok();
        g.target = duration;
        return release(g);
    }

    template <class Work>
    static bool validWork(const Work& w) {
        return w.durationNanos > 0 && w.cpuDurationNanos >= 0 && w.gpuDurationNanos >= 0;
    }

    template <class Work>
    ScopedAStatus report(Group& g, const Work& w, int64_t timestamp) {
        if (!validWork(w) || timestamp < g.lastSample)
            return invalid("invalid or stale work duration");
        g.lastSample = timestamp;
        if (w.durationNanos <= g.target || w.gpuDurationNanos > w.cpuDurationNanos)
            return release(g);
        return pulse(g);
    }

    ScopedAStatus hint(Group& g, SessionHint h) {
        switch (h) {
            case SessionHint::CPU_LOAD_UP:
                return pulse(g);
            case SessionHint::CPU_LOAD_DOWN:
            case SessionHint::CPU_LOAD_RESET:
                return release(g);
            default:
                return ScopedAStatus::fromExceptionCode(EX_UNSUPPORTED_OPERATION);
        }
    }

    ScopedAStatus mode(Group& g, SessionMode type, bool enabled) {
        if (type != SessionMode::POWER_EFFICIENCY)
            return ScopedAStatus::fromExceptionCode(EX_UNSUPPORTED_OPERATION);
        g.efficient = enabled;
        return enabled ? release(g) : ScopedAStatus::ok();
    }

    void receive(Owner owner, const ChannelMessage& msg) {
        std::lock_guard guard(lock);
        auto it = groups.find(msg.sessionID);
        // A channel can contain messages queued before a session was closed.
        if (it == groups.end() || it->second.owner != owner) return;
        Group& g = it->second;
        const auto& data = msg.data;
        using Tag = Message::Tag;
        auto dispatch = [&]() -> ScopedAStatus {
            switch (data.getTag()) {
                case Tag::workDuration:
                    return report(g, data.get<Tag::workDuration>(), msg.timeStampNanos);
                case Tag::targetDuration:
                    return target(g, data.get<Tag::targetDuration>());
                case Tag::hint:
                    return hint(g, data.get<Tag::hint>());
                case Tag::mode: {
                    const auto& m = data.get<Tag::mode>();
                    return mode(g, m.modeInt, m.enabled);
                }
                default:
                    return invalid("unknown FMQ tag");
            }
        };
        auto status = dispatch();
        if (!status.isOk())
            __android_log_print(ANDROID_LOG_ERROR, kLog, "session %d FMQ: %s", msg.sessionID,
                                status.getDescription().c_str());
    }
};

class Session final : public BnPowerHintSession {
    const std::shared_ptr<Controller> state;
    const int32_t id;
    template <class Fn>
    ScopedAStatus update(Fn fn) {
        std::lock_guard guard(state->lock);
        auto it = state->groups.find(id);
        if (it == state->groups.end()) return failed("closed session");
        return fn(it->second);
    }

public:
    Session(std::shared_ptr<Controller> s, int32_t n) : state(std::move(s)), id(n) {}
    ~Session() override { close(); }
    ScopedAStatus close() override {
        std::lock_guard guard(state->lock);
        auto it = state->groups.find(id);
        if (it == state->groups.end()) return ScopedAStatus::ok();
        auto status = state->release(it->second);
        state->groups.erase(it);
        return status;
    }
    ScopedAStatus pause() override {
        return update([&](Group& g) {
            g.paused = true;
            return state->release(g);
        });
    }
    ScopedAStatus resume() override {
        return update([](Group& g) {
            g.paused = false;
            return ScopedAStatus::ok();
        });
    }
    ScopedAStatus setThreads(const std::vector<int32_t>& threads) override {
        if (!validThreads(threads)) return invalid("empty or invalid thread list");
        return update([&](Group& g) {
            if (g.threads == threads) return ScopedAStatus::ok();
            g.threads = threads;
            return state->release(g);
        });
    }
    ScopedAStatus updateTargetWorkDuration(int64_t ns) override {
        return update([&](Group& g) { return state->target(g, ns); });
    }
    ScopedAStatus reportActualWorkDuration(const std::vector<WorkDuration>& batch) override {
        if (batch.empty()) return invalid("no work samples");
        const auto* latest = &batch.front();
        for (const auto& w : batch) {
            if (!Controller::validWork(w) || w.timeStampNanos < 0)
                return invalid("invalid batch sample");
            if (w.timeStampNanos >= latest->timeStampNanos) latest = &w;
        }
        return update([&](Group& g) { return state->report(g, *latest, latest->timeStampNanos); });
    }
    ScopedAStatus sendHint(SessionHint h) override {
        return update([&](Group& g) { return state->hint(g, h); });
    }
    ScopedAStatus setMode(SessionMode m, bool enabled) override {
        return update([&](Group& g) { return state->mode(g, m, enabled); });
    }
    ScopedAStatus getSessionConfig(SessionConfig* config) override {
        return update([&](Group&) {
            config->id = id;
            return ScopedAStatus::ok();
        });
    }
};

class Channel {
    Controller& controller;
    const Owner owner;
    Queue queue{64, true};
    Flag* event = nullptr;
    pthread_t worker{};
    bool started = false;
    std::atomic<bool> stopped{false};
    void loop() {
        pthread_setname_np(pthread_self(), "TB-ADPF");
        while (!stopped.load()) {
            uint32_t flags;
            if (event->wait(kWrite | kStop, &flags, 0, true) != 0) break;
            if (stopped.load()) return;
            const auto n = queue.availableToRead();
            if (n > queue.getQuantumCount()) break;
            for (size_t i = 0; i < n; i++) {
                ChannelMessage msg;
                if (!queue.read(&msg)) return broken();
                controller.receive(owner, msg);
            }
            if (n && event->wake(kRead) != 0) break;
        }
        if (!stopped.load()) broken();
    }
    void broken() {
        stopped.store(true);
        if (event->wake(kRead)) failed("FMQ writer wake failed");
        __android_log_print(ANDROID_LOG_ERROR, kLog, "FMQ failed tgid=%d uid=%d", owner.first,
                            owner.second);
    }

public:
    Channel(Controller& state, Owner key) : controller(state), owner(key) {}
    bool start() {
        if (!queue.isValid() || Flag::createEventFlag(queue.getEventFlagWord(), &event) != 0)
            return false;
        int rc = pthread_create(
                &worker, nullptr,
                [](void* ptr) -> void* {
                    static_cast<Channel*>(ptr)->loop();
                    return nullptr;
                },
                this);
        if (rc) __android_log_print(ANDROID_LOG_ERROR, kLog, "pthread_create: %d", rc);
        started = rc == 0;
        return started;
    }
    ~Channel() {
        if (started) {
            stopped.store(true);
            if (event->wake(kStop | kRead)) failed("FMQ stop signal failed");
            const int rc = pthread_join(worker, nullptr);
            if (rc) __android_log_assert("pthread_join", kLog, "FMQ join error: %d", rc);
        }
        if (event && Flag::deleteEventFlag(&event)) failed("FMQ event release failed");
    }
    bool isStopped() const { return stopped.load(); }
    ScopedAStatus config(ChannelConfig* out) {
        if (stopped.load()) return failed("FMQ consumer stopped");
        out->channelDescriptor = queue.dupeDesc();
        out->readFlagBitmask = kRead;
        out->writeFlagBitmask = kWrite;
        return ScopedAStatus::ok();
    }
};
} // namespace

// IPower has a single Binder thread. FMQ consumers never touch the channel map.
struct Sessions::Store {
    std::shared_ptr<Controller> state;
    std::map<Owner, std::unique_ptr<Channel>> channels;
};

Sessions::Sessions(std::shared_ptr<PerfHints> hints) : store(std::make_unique<Store>()) {
    store->state = std::make_shared<Controller>(std::move(hints));
}
Sessions::~Sessions() = default;

void Sessions::describe(SupportInfo* info) {
    auto bit = [](auto x) { return int64_t{1} << static_cast<unsigned>(x); };
    info->usesSessions = true;
    info->sessionHints = bit(SessionHint::CPU_LOAD_UP) | bit(SessionHint::CPU_LOAD_DOWN) |
            bit(SessionHint::CPU_LOAD_RESET);
    info->sessionModes = bit(SessionMode::POWER_EFFICIENCY);
    info->sessionTags = bit(SessionTag::OTHER) | bit(SessionTag::SURFACEFLINGER) |
            bit(SessionTag::HWUI) | bit(SessionTag::GAME) | bit(SessionTag::APP) |
            bit(SessionTag::SYSUI);
}

ScopedAStatus Sessions::create(int32_t tgid, int32_t uid, const std::vector<int32_t>& threads,
                               int64_t target, SessionTag tag, SessionConfig* config,
                               std::shared_ptr<IPowerHintSession>* result) {
    if (tgid <= 0 || uid < 0 || target <= 0 || !validThreads(threads) || tag < SessionTag::OTHER ||
        tag > SessionTag::SYSUI)
        return invalid("invalid session arguments");
    auto& s = *store->state;
    std::lock_guard guard(s.lock);
    if (s.lastId == INT32_MAX) return failed("session IDs exhausted");
    int32_t id = ++s.lastId;
    s.groups.emplace(id, Group{{tgid, uid}, threads, target});
    config->id = id;
    *result = ndk::SharedRefBase::make<Session>(store->state, id);
    return ScopedAStatus::ok();
}

ScopedAStatus Sessions::open(int32_t tgid, int32_t uid, ChannelConfig* out) {
    if (tgid <= 0 || uid < 0) return invalid("invalid channel owner");
    Owner key{tgid, uid};
    auto it = store->channels.find(key);
    if (it == store->channels.end()) {
        auto channel = std::make_unique<Channel>(*store->state, key);
        if (!channel->start()) return failed("cannot open ADPF channel");
        it = store->channels.emplace(key, std::move(channel)).first;
    }
    return it->second->config(out);
}

ScopedAStatus Sessions::close(int32_t tgid, int32_t uid) {
    auto it = store->channels.find({tgid, uid});
    if (it == store->channels.end()) return invalid("unknown channel");
    bool broken = it->second->isStopped();
    store->channels.erase(it);
    return broken ? failed("closing broken FMQ") : ScopedAStatus::ok();
}

bool Sessions::interactive(bool enabled) {
    auto& s = *store->state;
    std::lock_guard guard(s.lock);
    s.interactive = enabled;
    if (enabled) return true;
    if (!s.hints->end(kVote)) return false;
    for (auto& entry : s.groups) entry.second.until = {};
    return true;
}
} // namespace tb371fc
