/*
 * Copyright (C) 2021 The Android Open Source Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

#include <android/binder_interface_utils.h>
#include <health-impl/ChargerUtils.h>
#include <health-impl/Health.h>
#include <health/utils.h>

using aidl::android::hardware::health::HalHealthLoop;
using aidl::android::hardware::health::Health;
using aidl::android::hardware::health::charger::ChargerCallback;
using aidl::android::hardware::health::charger::ChargerModeMain;

namespace {

// This board's MM8013 reports -1000 * signed 16-bit register units.
// Both IHealth APIs define positive current as net charge entering the cell.
class Tb371fcHealth final : public Health {
  public:
    using Health::Health;

    ndk::ScopedAStatus getCurrentNowMicroamps(int32_t* out) override {
        auto status = Health::getCurrentNowMicroamps(out);
        if (status.isOk()) *out = -*out;
        return status;
    }

  protected:
    void UpdateHealthInfo(aidl::android::hardware::health::HealthInfo* info) override {
        info->batteryCurrentMicroamps = -info->batteryCurrentMicroamps;
    }
};

}  // namespace

int main(int argc, char** argv) {
    auto config = std::make_unique<healthd_config>();
    ::android::hardware::health::InitHealthdConfig(config.get());
    // MM8013 exports remaining capacity in uAh, the unit used by IHealth.
    config->batteryChargeCounterPath = android::String8("/sys/class/power_supply/mm8013/charge_now");
    auto health = ndk::SharedRefBase::make<Tb371fcHealth>("default", std::move(config));

    if (argc == 2 && std::string_view(argv[1]) == "--charger") {
        return ChargerModeMain(health, std::make_shared<ChargerCallback>(health));
    }
    return std::make_shared<HalHealthLoop>(health, health)->StartLoop();
}
