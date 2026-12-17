// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCFingerprint"

#include "Fingerprint.h"

#include <aidl/android/hardware/biometrics/common/CommonProps.h>
#include <aidl/android/hardware/biometrics/common/SensorStrength.h>
#include <aidl/android/hardware/biometrics/fingerprint/AcquiredInfo.h>
#include <aidl/android/hardware/biometrics/fingerprint/Error.h>
#include <aidl/android/hardware/biometrics/fingerprint/FingerprintSensorType.h>
#include <aidl/android/hardware/biometrics/fingerprint/SensorLocation.h>
#include <endian.h>
#include <hardware/hw_auth_token.h>
#include <log/log.h>
#include <sys/stat.h>

#include <cstring>
#include <string>

namespace tb371fc::fingerprint {
namespace {

using ::aidl::android::hardware::biometrics::common::SensorStrength;
using ::aidl::android::hardware::biometrics::fingerprint::AcquiredInfo;
using ::aidl::android::hardware::biometrics::fingerprint::Error;
using ::aidl::android::hardware::biometrics::fingerprint::FingerprintSensorType;
using ::aidl::android::hardware::biometrics::fingerprint::SensorLocation;

constexpr int32_t kSensorId = 1;

class CancelSignal : public BnCancellationSignal {
  public:
    explicit CancelSignal(std::weak_ptr<Tb371fcSession> session) : session_(std::move(session)) {}
    ScopedAStatus cancel() override {
        if (auto s = session_.lock()) {
            s->cancelOp();
        }
        return ScopedAStatus::ok();
    }

  private:
    std::weak_ptr<Tb371fcSession> session_;
};

hw_auth_token_t toLegacyHat(const HardwareAuthToken& in) {
    hw_auth_token_t out{};
    out.version = 0;
    out.challenge = static_cast<uint64_t>(in.challenge);
    out.user_id = static_cast<uint64_t>(in.userId);
    out.authenticator_id = static_cast<uint64_t>(in.authenticatorId);
    out.authenticator_type = htobe32(static_cast<uint32_t>(in.authenticatorType));
    out.timestamp = htobe64(static_cast<uint64_t>(in.timestamp.milliSeconds));
    size_t macLen = std::min(sizeof(out.hmac), in.mac.size());
    if (macLen > 0) memcpy(out.hmac, in.mac.data(), macLen);
    return out;
}

HardwareAuthToken fromLegacyHat(const hw_auth_token_t& in) {
    HardwareAuthToken out{};
    out.challenge = static_cast<int64_t>(in.challenge);
    out.userId = static_cast<int64_t>(in.user_id);
    out.authenticatorId = static_cast<int64_t>(in.authenticator_id);
    out.authenticatorType = static_cast<::aidl::android::hardware::keymaster::HardwareAuthenticatorType>(
        be32toh(in.authenticator_type));
    out.timestamp.milliSeconds = static_cast<int64_t>(be64toh(in.timestamp));
    out.mac.assign(in.hmac, in.hmac + sizeof(in.hmac));
    return out;
}

std::pair<Error, int32_t> mapError(fingerprint_error_t e) {
    switch (e) {
        case FINGERPRINT_ERROR_HW_UNAVAILABLE:
            return {Error::HW_UNAVAILABLE, 0};
        case FINGERPRINT_ERROR_UNABLE_TO_PROCESS:
            return {Error::UNABLE_TO_PROCESS, 0};
        case FINGERPRINT_ERROR_TIMEOUT:
            return {Error::TIMEOUT, 0};
        case FINGERPRINT_ERROR_NO_SPACE:
            return {Error::NO_SPACE, 0};
        case FINGERPRINT_ERROR_CANCELED:
            return {Error::CANCELED, 0};
        case FINGERPRINT_ERROR_UNABLE_TO_REMOVE:
            return {Error::UNABLE_TO_REMOVE, 0};
        case FINGERPRINT_ERROR_LOCKOUT:
            return {Error::UNABLE_TO_PROCESS, 0};
        default:
            if (e >= FINGERPRINT_ERROR_VENDOR_BASE) {
                return {Error::VENDOR, static_cast<int32_t>(e - FINGERPRINT_ERROR_VENDOR_BASE)};
            }
            return {Error::UNKNOWN, 0};
    }
}

std::pair<AcquiredInfo, int32_t> mapAcquired(fingerprint_acquired_info_t info) {
    switch (info) {
        case FINGERPRINT_ACQUIRED_GOOD:
            return {AcquiredInfo::GOOD, 0};
        case FINGERPRINT_ACQUIRED_PARTIAL:
            return {AcquiredInfo::PARTIAL, 0};
        case FINGERPRINT_ACQUIRED_INSUFFICIENT:
            return {AcquiredInfo::INSUFFICIENT, 0};
        case FINGERPRINT_ACQUIRED_IMAGER_DIRTY:
            return {AcquiredInfo::SENSOR_DIRTY, 0};
        case FINGERPRINT_ACQUIRED_TOO_SLOW:
            return {AcquiredInfo::TOO_SLOW, 0};
        case FINGERPRINT_ACQUIRED_TOO_FAST:
            return {AcquiredInfo::TOO_FAST, 0};
        default:
            if (info >= FINGERPRINT_ACQUIRED_VENDOR_BASE) {
                return {AcquiredInfo::VENDOR,
                        static_cast<int32_t>(info - FINGERPRINT_ACQUIRED_VENDOR_BASE)};
            }
            return {AcquiredInfo::UNKNOWN, 0};
    }
}

}  // namespace

Tb371fcFingerprint* Tb371fcFingerprint::sInstance_ = nullptr;

// ======================== Tb371fcSession ========================

Tb371fcSession::Tb371fcSession(fingerprint_device_t* dev, int32_t userId,
                               std::shared_ptr<ISessionCallback> cb)
    : dev_(dev), userId_(userId), cb_(std::move(cb)) {
    std::string path = "/data/vendor_de/" + std::to_string(userId_) + "/fpdata";
    mkdir(path.c_str(), 0700);
    if (dev_ && dev_->set_active_group) {
        int rc = dev_->set_active_group(dev_, static_cast<uint32_t>(userId_), path.c_str());
        ALOGI("set_active_group(user=%d, path=%s) -> %d", userId_, path.c_str(), rc);
    }
}

Tb371fcSession::~Tb371fcSession() { close(); }

void Tb371fcSession::cancelOp() {
    fingerprint_device_t* dev = nullptr;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return;
        dev = dev_;
    }
    if (dev && dev->cancel) {
        dev->cancel(dev);
    }
}

ScopedAStatus Tb371fcSession::generateChallenge() {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->pre_enroll) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        dev = dev_;
        cb = cb_;
    }
    int64_t ch = static_cast<int64_t>(dev->pre_enroll(dev));
    if (cb) cb->onChallengeGenerated(ch);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::revokeChallenge(int64_t challenge) {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->post_enroll) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        dev = dev_;
        cb = cb_;
    }
    dev->post_enroll(dev);
    if (cb) cb->onChallengeRevoked(challenge);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::enroll(const HardwareAuthToken& hat,
                                     std::shared_ptr<ICancellationSignal>* _aidl_return) {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    int32_t uid = 0;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->enroll) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        dev = dev_;
        cb = cb_;
        uid = userId_;
    }
    hw_auth_token_t legacy = toLegacyHat(hat);
    int rc = dev->enroll(dev, &legacy, static_cast<uint32_t>(uid), 60);
    if (rc != 0) {
        ALOGE("enroll failed: %d", rc);
        if (cb) cb->onError(Error::UNABLE_TO_PROCESS, rc);
    }
    *_aidl_return = ndk::SharedRefBase::make<CancelSignal>(
        std::static_pointer_cast<Tb371fcSession>(ref<Tb371fcSession>()));
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::authenticate(int64_t operationId,
                                           std::shared_ptr<ICancellationSignal>* _aidl_return) {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    int32_t uid = 0;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->authenticate) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        dev = dev_;
        cb = cb_;
        uid = userId_;
    }
    int rc = dev->authenticate(dev, static_cast<uint64_t>(operationId), static_cast<uint32_t>(uid));
    if (rc != 0) {
        ALOGE("authenticate failed: %d", rc);
        if (cb) cb->onError(Error::UNABLE_TO_PROCESS, rc);
    }
    *_aidl_return = ndk::SharedRefBase::make<CancelSignal>(
        std::static_pointer_cast<Tb371fcSession>(ref<Tb371fcSession>()));
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::detectInteraction(
    std::shared_ptr<ICancellationSignal>* _aidl_return) {
    return authenticate(0, _aidl_return);
}

ScopedAStatus Tb371fcSession::enumerateEnrollments() {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->enumerate) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        enumeratedIds_.clear();
        dev = dev_;
        cb = cb_;
    }
    int rc = dev->enumerate(dev);
    if (rc != 0) {
        ALOGE("enumerate failed: %d", rc);
        if (cb) cb->onEnrollmentsEnumerated({});
    }
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::removeEnrollments(const std::vector<int32_t>& enrollmentIds) {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    int32_t uid = 0;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->remove) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        removedIds_.clear();
        dev = dev_;
        cb = cb_;
        uid = userId_;
    }
    for (int32_t id : enrollmentIds) {
        dev->remove(dev, static_cast<uint32_t>(uid), static_cast<uint32_t>(id));
    }
    if (enrollmentIds.empty() && cb) {
        cb->onEnrollmentsRemoved({});
    }
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::getAuthenticatorId() {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !dev_ || !dev_->get_authenticator_id) {
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        }
        dev = dev_;
        cb = cb_;
    }
    int64_t id = static_cast<int64_t>(dev->get_authenticator_id(dev));
    if (cb) cb->onAuthenticatorIdRetrieved(id);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::invalidateAuthenticatorId() {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        dev = dev_;
        cb = cb_;
    }
    int64_t id = (dev && dev->get_authenticator_id)
                     ? static_cast<int64_t>(dev->get_authenticator_id(dev))
                     : 0;
    if (cb) cb->onAuthenticatorIdInvalidated(id);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::resetLockout(const HardwareAuthToken&) {
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        cb = cb_;
    }
    if (cb) cb->onLockoutCleared();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::close() {
    fingerprint_device_t* dev = nullptr;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return ScopedAStatus::ok();
        closed_ = true;
        dev = dev_;
        cb = std::move(cb_);
    }
    if (dev && dev->cancel) dev->cancel(dev);
    if (cb) cb->onSessionClosed();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcSession::onPointerDown(int32_t, int32_t, int32_t, float, float) {
    return ScopedAStatus::ok();
}
ScopedAStatus Tb371fcSession::onPointerUp(int32_t) { return ScopedAStatus::ok(); }
ScopedAStatus Tb371fcSession::onUiReady() { return ScopedAStatus::ok(); }
ScopedAStatus Tb371fcSession::authenticateWithContext(
    int64_t operationId, const OperationContext&,
    std::shared_ptr<ICancellationSignal>* _aidl_return) {
    return authenticate(operationId, _aidl_return);
}
ScopedAStatus Tb371fcSession::enrollWithContext(
    const HardwareAuthToken& hat, const OperationContext&,
    std::shared_ptr<ICancellationSignal>* _aidl_return) {
    return enroll(hat, _aidl_return);
}
ScopedAStatus Tb371fcSession::detectInteractionWithContext(
    const OperationContext&, std::shared_ptr<ICancellationSignal>* _aidl_return) {
    return detectInteraction(_aidl_return);
}
ScopedAStatus Tb371fcSession::onPointerDownWithContext(const PointerContext&) {
    return ScopedAStatus::ok();
}
ScopedAStatus Tb371fcSession::onPointerUpWithContext(const PointerContext&) {
    return ScopedAStatus::ok();
}
ScopedAStatus Tb371fcSession::onContextChanged(const OperationContext&) {
    return ScopedAStatus::ok();
}
ScopedAStatus Tb371fcSession::onPointerCancelWithContext(const PointerContext&) {
    return ScopedAStatus::ok();
}
ScopedAStatus Tb371fcSession::setIgnoreDisplayTouches(bool) { return ScopedAStatus::ok(); }

void Tb371fcSession::handleHalMessage(const fingerprint_msg_t* msg) {
    if (!msg) return;
    std::shared_ptr<ISessionCallback> cb;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_ || !cb_) return;
        cb = cb_;
    }

    switch (msg->type) {
        case FINGERPRINT_ERROR: {
            if (msg->data.error == FINGERPRINT_ERROR_LOCKOUT) {
                cb->onLockoutTimed(30000);
            } else {
                auto [err, vendorCode] = mapError(msg->data.error);
                cb->onError(err, vendorCode);
            }
            break;
        }
        case FINGERPRINT_ACQUIRED: {
            auto [info, vendorCode] = mapAcquired(msg->data.acquired.acquired_info);
            cb->onAcquired(info, vendorCode);
            break;
        }
        case FINGERPRINT_TEMPLATE_ENROLLING: {
            cb->onEnrollmentProgress(static_cast<int32_t>(msg->data.enroll.finger.fid),
                                     static_cast<int32_t>(msg->data.enroll.samples_remaining));
            break;
        }
        case FINGERPRINT_AUTHENTICATED: {
            int32_t fid = static_cast<int32_t>(msg->data.authenticated.finger.fid);
            if (fid != 0) {
                cb->onAuthenticationSucceeded(fid, fromLegacyHat(msg->data.authenticated.hat));
            } else {
                cb->onAuthenticationFailed();
            }
            break;
        }
        case FINGERPRINT_TEMPLATE_REMOVED: {
            std::vector<int32_t> done;
            {
                std::lock_guard<std::mutex> g(lock_);
                if (msg->data.removed.finger.fid != 0) {
                    removedIds_.push_back(static_cast<int32_t>(msg->data.removed.finger.fid));
                }
                if (msg->data.removed.remaining_templates == 0) {
                    done.swap(removedIds_);
                }
            }
            if (!done.empty() || msg->data.removed.remaining_templates == 0) {
                cb->onEnrollmentsRemoved(done);
            }
            break;
        }
        case FINGERPRINT_TEMPLATE_ENUMERATING: {
            bool finished = false;
            std::vector<int32_t> done;
            {
                std::lock_guard<std::mutex> g(lock_);
                if (msg->data.enumerated.finger.fid != 0) {
                    enumeratedIds_.push_back(static_cast<int32_t>(msg->data.enumerated.finger.fid));
                }
                if (msg->data.enumerated.remaining_templates == 0) {
                    done.swap(enumeratedIds_);
                    finished = true;
                }
            }
            if (finished) cb->onEnrollmentsEnumerated(done);
            break;
        }
        default:
            break;
    }
}

// ======================== Tb371fcFingerprint ========================

Tb371fcFingerprint::Tb371fcFingerprint() {
    sInstance_ = this;
    const hw_module_t* hwMod = nullptr;
    int err = hw_get_module(FINGERPRINT_HARDWARE_MODULE_ID, &hwMod);
    if (err != 0 || !hwMod) {
        ALOGE("hw_get_module(%s) failed: %d", FINGERPRINT_HARDWARE_MODULE_ID, err);
        return;
    }
    hw_device_t* device = nullptr;
    err = hwMod->methods->open(hwMod, nullptr, &device);
    if (err != 0 || !device) {
        ALOGE("fingerprint module open failed: %d", err);
        return;
    }
    dev_ = reinterpret_cast<fingerprint_device_t*>(device);
    err = dev_->set_notify(dev_, Tb371fcFingerprint::halNotify);
    if (err != 0) {
        ALOGE("fingerprint set_notify failed: %d", err);
        dev_->common.close(&dev_->common);
        dev_ = nullptr;
        return;
    }
    ALOGI("Goodix fingerprint HAL opened successfully via fingerprint.default.so");
}

Tb371fcFingerprint::~Tb371fcFingerprint() {
    if (dev_) {
        dev_->common.close(&dev_->common);
        dev_ = nullptr;
    }
    if (sInstance_ == this) sInstance_ = nullptr;
}

void Tb371fcFingerprint::halNotify(const fingerprint_msg_t* msg) {
    if (!sInstance_) return;
    std::shared_ptr<Tb371fcSession> sess;
    {
        std::lock_guard<std::mutex> g(sInstance_->lock_);
        sess = sInstance_->activeSession_.lock();
    }
    if (sess) sess->handleHalMessage(msg);
}

ScopedAStatus Tb371fcFingerprint::getSensorProps(std::vector<SensorProps>* _aidl_return) {
    _aidl_return->clear();
    if (!dev_) return ScopedAStatus::ok();
    SensorProps prop{};
    prop.commonProps.sensorId = kSensorId;
    prop.commonProps.sensorStrength = SensorStrength::STRONG;
    prop.commonProps.maxEnrollmentsPerUser = 5;
    prop.sensorType = FingerprintSensorType::POWER_BUTTON;
    prop.supportsNavigationGestures = false;
    prop.supportsDetectInteraction = false;
    prop.halHandlesDisplayTouches = false;
    prop.halControlsIllumination = false;
    SensorLocation loc{};
    loc.display = "";
    loc.sensorLocationX = 0;
    loc.sensorLocationY = 0;
    loc.sensorRadius = 0;
    prop.sensorLocations.push_back(loc);
    _aidl_return->push_back(prop);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcFingerprint::createSession(int32_t sensorId, int32_t userId,
                                                const std::shared_ptr<ISessionCallback>& cb,
                                                std::shared_ptr<ISession>* _aidl_return) {
    if (!dev_ || sensorId != kSensorId || !cb) {
        return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_ARGUMENT);
    }
    std::shared_ptr<Tb371fcSession> prev;
    {
        std::lock_guard<std::mutex> g(lock_);
        prev = activeSession_.lock();
        activeSession_.reset();
    }
    if (prev) {
        prev->close();
    }
    auto sess = ndk::SharedRefBase::make<Tb371fcSession>(dev_, userId, cb);
    {
        std::lock_guard<std::mutex> g(lock_);
        activeSession_ = sess;
    }
    *_aidl_return = sess;
    return ScopedAStatus::ok();
}

}  // namespace tb371fc::fingerprint
