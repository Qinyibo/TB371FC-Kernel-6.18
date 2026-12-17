// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <aidl/android/hardware/biometrics/common/BnCancellationSignal.h>
#include <aidl/android/hardware/biometrics/fingerprint/BnFingerprint.h>
#include <aidl/android/hardware/biometrics/fingerprint/BnSession.h>
#include <hardware/fingerprint.h>

#include <memory>
#include <mutex>
#include <vector>

namespace tb371fc::fingerprint {

using ::aidl::android::hardware::biometrics::common::BnCancellationSignal;
using ::aidl::android::hardware::biometrics::common::ICancellationSignal;
using ::aidl::android::hardware::biometrics::common::OperationContext;
using ::aidl::android::hardware::biometrics::fingerprint::BnFingerprint;
using ::aidl::android::hardware::biometrics::fingerprint::BnSession;
using ::aidl::android::hardware::biometrics::fingerprint::ISession;
using ::aidl::android::hardware::biometrics::fingerprint::ISessionCallback;
using ::aidl::android::hardware::biometrics::fingerprint::PointerContext;
using ::aidl::android::hardware::biometrics::fingerprint::SensorProps;
using ::aidl::android::hardware::keymaster::HardwareAuthToken;
using ::ndk::ScopedAStatus;

class Tb371fcSession : public BnSession {
  public:
    Tb371fcSession(fingerprint_device_t* dev, int32_t userId,
                   std::shared_ptr<ISessionCallback> cb);
    ~Tb371fcSession() override;

    ScopedAStatus generateChallenge() override;
    ScopedAStatus revokeChallenge(int64_t challenge) override;
    ScopedAStatus enroll(const HardwareAuthToken& hat,
                         std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus authenticate(int64_t operationId,
                               std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus detectInteraction(
        std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus enumerateEnrollments() override;
    ScopedAStatus removeEnrollments(const std::vector<int32_t>& enrollmentIds) override;
    ScopedAStatus getAuthenticatorId() override;
    ScopedAStatus invalidateAuthenticatorId() override;
    ScopedAStatus resetLockout(const HardwareAuthToken& hat) override;
    ScopedAStatus close() override;
    ScopedAStatus onPointerDown(int32_t pointerId, int32_t x, int32_t y, float minor,
                                float major) override;
    ScopedAStatus onPointerUp(int32_t pointerId) override;
    ScopedAStatus onUiReady() override;
    ScopedAStatus authenticateWithContext(
        int64_t operationId, const OperationContext& context,
        std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus enrollWithContext(
        const HardwareAuthToken& hat, const OperationContext& context,
        std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus detectInteractionWithContext(
        const OperationContext& context,
        std::shared_ptr<ICancellationSignal>* _aidl_return) override;
    ScopedAStatus onPointerDownWithContext(const PointerContext& context) override;
    ScopedAStatus onPointerUpWithContext(const PointerContext& context) override;
    ScopedAStatus onContextChanged(const OperationContext& context) override;
    ScopedAStatus onPointerCancelWithContext(const PointerContext& context) override;
    ScopedAStatus setIgnoreDisplayTouches(bool shouldIgnore) override;

    void cancelOp();
    void handleHalMessage(const fingerprint_msg_t* msg);

  private:
    fingerprint_device_t* dev_;
    int32_t userId_;
    std::shared_ptr<ISessionCallback> cb_;
    std::mutex lock_;
    bool closed_ = false;
    std::vector<int32_t> enumeratedIds_;
    std::vector<int32_t> removedIds_;
};

class Tb371fcFingerprint : public BnFingerprint {
  public:
    Tb371fcFingerprint();
    ~Tb371fcFingerprint() override;

    bool isReady() const { return dev_ != nullptr; }

    ScopedAStatus getSensorProps(std::vector<SensorProps>* _aidl_return) override;
    ScopedAStatus createSession(int32_t sensorId, int32_t userId,
                                const std::shared_ptr<ISessionCallback>& cb,
                                std::shared_ptr<ISession>* _aidl_return) override;

  private:
    static void halNotify(const fingerprint_msg_t* msg);

    fingerprint_device_t* dev_ = nullptr;
    std::mutex lock_;
    std::weak_ptr<Tb371fcSession> activeSession_;
    static Tb371fcFingerprint* sInstance_;
};

}  // namespace tb371fc::fingerprint
