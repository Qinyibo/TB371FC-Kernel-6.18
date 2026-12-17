// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <aidl/android/hardware/gatekeeper/BnGatekeeper.h>
#include <cstdint>
#include <mutex>
#include <vector>

struct QSEECom_handle;

namespace aidl::android::hardware::gatekeeper {

class QseeGatekeeper : public BnGatekeeper {
  public:
    QseeGatekeeper();
    ~QseeGatekeeper() override;

    bool init();

    ::ndk::ScopedAStatus enroll(int32_t uid,
                                const std::vector<uint8_t>& currentPasswordHandle,
                                const std::vector<uint8_t>& currentPassword,
                                const std::vector<uint8_t>& desiredPassword,
                                GatekeeperEnrollResponse* rsp) override;

    ::ndk::ScopedAStatus verify(int32_t uid, int64_t challenge,
                                const std::vector<uint8_t>& enrolledPasswordHandle,
                                const std::vector<uint8_t>& providedPassword,
                                GatekeeperVerifyResponse* rsp) override;

    ::ndk::ScopedAStatus deleteUser(int32_t uid) override;
    ::ndk::ScopedAStatus deleteAllUsers() override;

  private:
    using StartAppFn = int (*)(struct QSEECom_handle**, const char*, const char*, uint32_t);
    using ShutdownAppFn = int (*)(struct QSEECom_handle**);
    using SendCmdFn = int (*)(struct QSEECom_handle*, void*, uint32_t, void*, uint32_t);

    int sendCborLocked(uint32_t cmdId, const std::vector<uint8_t>& req,
                       std::vector<uint8_t>& rspOut, int32_t& taStatus);

    std::mutex mu_;
    void* qseeLib_ = nullptr;
    StartAppFn startApp_ = nullptr;
    ShutdownAppFn shutdownApp_ = nullptr;
    SendCmdFn sendCmd_ = nullptr;
    struct QSEECom_handle* handle_ = nullptr;
};

}  // namespace aidl::android::hardware::gatekeeper
