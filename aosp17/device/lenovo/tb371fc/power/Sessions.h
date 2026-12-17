// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <aidl/android/hardware/power/ChannelConfig.h>
#include <aidl/android/hardware/power/IPowerHintSession.h>
#include <aidl/android/hardware/power/SessionTag.h>
#include <aidl/android/hardware/power/SupportInfo.h>
#include "PerfHints.h"

namespace tb371fc {
namespace power = ::aidl::android::hardware::power;
class Sessions {
public:
    explicit Sessions(std::shared_ptr<PerfHints> hints);
    ~Sessions();
    static void describe(power::SupportInfo* info);
    static constexpr int64_t kPeriodNs = 1'000'000'000LL / 144;
    ndk::ScopedAStatus create(int32_t tgid, int32_t uid, const std::vector<int32_t>& threads,
                              int64_t target, power::SessionTag tag, power::SessionConfig* config,
                              std::shared_ptr<power::IPowerHintSession>* result);
    ndk::ScopedAStatus open(int32_t tgid, int32_t uid, power::ChannelConfig* channel);
    ndk::ScopedAStatus close(int32_t tgid, int32_t uid);
    bool interactive(bool enabled);

private:
    struct Store;
    std::unique_ptr<Store> store;
};
} // namespace tb371fc
