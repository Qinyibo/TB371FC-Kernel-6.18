#include "Sessions.h"
#include <aidl/android/hardware/power/BnPower.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <android/log.h>
#include <algorithm>
#include <cstdlib>

namespace {
using namespace aidl::android::hardware::power;
using Status = ndk::ScopedAStatus;
using Session = std::shared_ptr<IPowerHintSession>;

template<class T> constexpr int64_t bit(T type) {
    return int64_t{1} << static_cast<unsigned>(type);
}
constexpr auto modes = bit(Mode::INTERACTIVE) | bit(Mode::LAUNCH);
constexpr auto boosts = bit(Boost::INTERACTION) | bit(Boost::DISPLAY_UPDATE_IMMINENT);

template<class T> bool supports(T type, int64_t mask) {
    return static_cast<unsigned>(type) < 63 && (mask & bit(type)) != 0;
}
Status unavailable() { return Status::fromExceptionCode(EX_UNSUPPORTED_OPERATION); }

class BoardPower final : public BnPower {
    std::shared_ptr<tb371fc::PerfHints> hints;
    tb371fc::Sessions sessions;
    bool interactive = true;

    Status vote(const std::string& name, bool on, int ms = 0) {
        if (on ? hints->start(name, ms) : hints->end(name)) return Status::ok();
        __android_log_print(ANDROID_LOG_ERROR, "TB371FC-Power", "%s on=%d failed",
                            name.c_str(), on);
        return Status::fromExceptionCode(EX_ILLEGAL_STATE);
    }

  public:
    explicit BoardPower(std::unique_ptr<tb371fc::PerfHints> input) : hints(std::move(input)), sessions(hints) {}
    Status isModeSupported(Mode mode, bool* result) override {
        *result = supports(mode, modes);
        return Status::ok();
    }
    Status isBoostSupported(Boost boost, bool* result) override {
        *result = supports(boost, boosts);
        return Status::ok();
    }
    Status setMode(Mode mode, bool enabled) override {
        if (!supports(mode, modes)) return unavailable();
        if (mode == Mode::INTERACTIVE) {
            interactive = enabled;
            bool ok = sessions.interactive(enabled);
            if (enabled) return Status::ok();
            for (const auto* name : {"INTERACTION", "DISPLAY_UPDATE_IMMINENT", "LAUNCH"}) {
                if (!vote(name, false).isOk()) ok = false;
            }
            return ok ? Status::ok() : Status::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        if (enabled && !interactive) return Status::fromExceptionCode(EX_ILLEGAL_STATE);
        return vote(toString(mode), enabled);
    }
    Status setBoost(Boost type, int32_t ms) override {
        if (!supports(type, boosts)) return unavailable();
        if (ms < 0) return vote(toString(type), false);
        if (!interactive)
            return Status::fromExceptionCode(EX_ILLEGAL_STATE);
        // A timed DoHint overrides every action, including the short frequency floors.
        if (type == Boost::INTERACTION) return vote(toString(type), true);
        return vote(toString(type), true, std::min(ms, 150));
    }
    Status getSupportInfo(SupportInfo* out) override {
        *out = {};
        out->boosts = boosts;
        out->modes = modes;
        tb371fc::Sessions::describe(out);
        return Status::ok();
    }
    Status createHintSession(int32_t tgid, int32_t uid, const std::vector<int32_t>& tids,
                             int64_t target, Session* result) override {
        SessionConfig config;
        return sessions.create(tgid, uid, tids, target, SessionTag::OTHER, &config, result);
    }
    Status createHintSessionWithConfig(int32_t tgid, int32_t uid, const std::vector<int32_t>& tids,
        int64_t target, SessionTag tag, SessionConfig* config, Session* result) override {
        return sessions.create(tgid, uid, tids, target, tag, config, result);
    }
    Status getHintSessionPreferredRate(int64_t* ns) override {
        *ns = tb371fc::Sessions::kPeriodNs;
        return Status::ok();
    }
    Status getSessionChannel(int32_t tgid, int32_t uid, ChannelConfig* config) override {
        return sessions.open(tgid, uid, config);
    }
    Status closeSessionChannel(int32_t tgid, int32_t uid) override {
        return sessions.close(tgid, uid);
    }
    Status getCpuHeadroom(const CpuHeadroomParams&, CpuHeadroomResult*) override { return unavailable(); }
    Status getGpuHeadroom(const GpuHeadroomParams&, GpuHeadroomResult*) override { return unavailable(); }
    Status sendCompositionData(const std::vector<CompositionData>&) override { return unavailable(); }
    Status sendCompositionUpdate(const CompositionUpdate&) override { return unavailable(); }
};
}

int main() {
    auto hints = tb371fc::loadHints();
    if (!hints) {
        __android_log_print(ANDROID_LOG_ERROR, "TB371FC-Power", "Invalid powerhint configuration");
        return EXIT_FAILURE;
    }
    ABinderProcess_setThreadPoolMaxThreadCount(0);
    auto service = ndk::SharedRefBase::make<BoardPower>(std::move(hints));
    const std::string name = std::string(BoardPower::descriptor) + "/default";
    if (AServiceManager_addService(service->asBinder().get(), name.c_str()) != STATUS_OK)
        return EXIT_FAILURE;
    ABinderProcess_joinThreadPool();
    return EXIT_FAILURE;
}
