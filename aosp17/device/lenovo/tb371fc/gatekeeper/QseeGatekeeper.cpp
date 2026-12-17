// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "android.hardware.gatekeeper-service.tb371fc"

#include "QseeGatekeeper.h"

#include <android-base/logging.h>
#include <dlfcn.h>
#include <endian.h>
#include <cstring>

struct QSEECom_handle {
    unsigned char* ion_sbuffer;
};

namespace aidl::android::hardware::gatekeeper {
namespace {

constexpr uint32_t kQseeBufSize = 40960;  // 0xa000, matching keymaster64 TA
constexpr const char* kQseeLibPath = "/vendor/lib64/libQSEEComAPI.so";
constexpr const char* kTaDir = "/vendor/firmware_mnt/image";
constexpr const char* kTaName = "keymaster64";

constexpr uint32_t kCmdGetVersion = 0x200;
constexpr uint32_t kCmdGkEnroll = 0x21001;
constexpr uint32_t kCmdGkVerify = 0x21002;
constexpr uint32_t kCmdGkDeleteUser = 0x21003;
constexpr uint32_t kCmdGkDeleteAllUsers = 0x21004;

// Minimal RFC 8949 CBOR encoder/decoder for keymaster64 Gatekeeper maps.
void cborPutHead(std::vector<uint8_t>& out, uint8_t major, uint64_t val) {
    const uint8_t mt = static_cast<uint8_t>(major << 5);
    if (val < 24) {
        out.push_back(mt | static_cast<uint8_t>(val));
    } else if (val <= 0xff) {
        out.push_back(mt | 24);
        out.push_back(static_cast<uint8_t>(val));
    } else if (val <= 0xffff) {
        out.push_back(mt | 25);
        out.push_back(static_cast<uint8_t>(val >> 8));
        out.push_back(static_cast<uint8_t>(val));
    } else if (val <= 0xffffffffULL) {
        out.push_back(mt | 26);
        for (int s = 24; s >= 0; s -= 8) out.push_back(static_cast<uint8_t>(val >> s));
    } else {
        out.push_back(mt | 27);
        for (int s = 56; s >= 0; s -= 8) out.push_back(static_cast<uint8_t>(val >> s));
    }
}

void cborPutUint(std::vector<uint8_t>& out, uint64_t v) { cborPutHead(out, 0, v); }

void cborPutBstr(std::vector<uint8_t>& out, const std::vector<uint8_t>& b) {
    cborPutHead(out, 2, b.size());
    out.insert(out.end(), b.begin(), b.end());
}

bool cborReadHead(const uint8_t* p, size_t len, size_t& pos, uint8_t& major, uint64_t& val) {
    if (pos >= len) return false;
    const uint8_t b = p[pos++];
    major = b >> 5;
    const uint8_t ai = b & 0x1f;
    if (ai < 24) {
        val = ai;
        return true;
    }
    size_t extra = 0;
    if (ai == 24) extra = 1;
    else if (ai == 25) extra = 2;
    else if (ai == 26) extra = 4;
    else if (ai == 27) extra = 8;
    else return false;
    if (pos + extra > len) return false;
    val = 0;
    for (size_t i = 0; i < extra; ++i) val = (val << 8) | p[pos++];
    return true;
}

}  // namespace

QseeGatekeeper::QseeGatekeeper() = default;

QseeGatekeeper::~QseeGatekeeper() {
    std::lock_guard<std::mutex> lock(mu_);
    if (handle_ && shutdownApp_) {
        shutdownApp_(&handle_);
        handle_ = nullptr;
    }
    if (qseeLib_) {
        dlclose(qseeLib_);
        qseeLib_ = nullptr;
    }
}

bool QseeGatekeeper::init() {
    std::lock_guard<std::mutex> lock(mu_);
    qseeLib_ = dlopen(kQseeLibPath, RTLD_NOW);
    if (!qseeLib_) {
        LOG(ERROR) << "dlopen(" << kQseeLibPath << ") failed: " << dlerror();
        return false;
    }
    startApp_ = reinterpret_cast<StartAppFn>(dlsym(qseeLib_, "QSEECom_start_app"));
    shutdownApp_ = reinterpret_cast<ShutdownAppFn>(dlsym(qseeLib_, "QSEECom_shutdown_app"));
    sendCmd_ = reinterpret_cast<SendCmdFn>(dlsym(qseeLib_, "QSEECom_send_cmd"));
    if (!startApp_ || !shutdownApp_ || !sendCmd_) {
        LOG(ERROR) << "Missing QSEECom symbols in " << kQseeLibPath;
        return false;
    }
    int rc = startApp_(&handle_, kTaDir, kTaName, kQseeBufSize);
    if (rc != 0 || !handle_ || !handle_->ion_sbuffer) {
        LOG(ERROR) << "QSEECom_start_app(" << kTaName << ") failed: rc=" << rc;
        return false;
    }
    // Verify keymaster64 TA speaks QCBOR Gatekeeper (major >= 4, api_minor >= 1).
    std::memset(handle_->ion_sbuffer, 0, kQseeBufSize);
    auto* req = reinterpret_cast<uint32_t*>(handle_->ion_sbuffer);
    auto* rsp = reinterpret_cast<uint32_t*>(handle_->ion_sbuffer + 4);
    req[0] = kCmdGetVersion;
    rc = sendCmd_(handle_, req, 4, rsp, kQseeBufSize - 4);
    if (rc != 0 || static_cast<int32_t>(rsp[0]) != 0) {
        LOG(ERROR) << "keymaster64 GET_VERSION failed: rc=" << rc
                   << " status=" << static_cast<int32_t>(rsp[0]);
        return false;
    }
    LOG(INFO) << "Connected to TrustZone " << kTaName << " major=" << rsp[1]
              << " api_minor=" << rsp[2] << " ta_major=" << rsp[3] << " ta_minor=" << rsp[4];
    if (rsp[1] < 4 || (rsp[1] == 4 && rsp[2] == 0)) {
        LOG(ERROR) << "Unsupported legacy keymaster64 TA version";
        return false;
    }
    return true;
}

int QseeGatekeeper::sendCborLocked(uint32_t cmdId, const std::vector<uint8_t>& req,
                                   std::vector<uint8_t>& rspOut, int32_t& taStatus) {
    if (!handle_ || !handle_->ion_sbuffer) return -1;
    if (req.size() + 16 > kQseeBufSize) return -2;

    std::memset(handle_->ion_sbuffer, 0, kQseeBufSize);
    std::memcpy(handle_->ion_sbuffer, &cmdId, sizeof(cmdId));
    if (!req.empty()) {
        std::memcpy(handle_->ion_sbuffer + 4, req.data(), req.size());
    }
    const uint32_t sendLen = static_cast<uint32_t>(req.size()) + 4;
    const uint32_t rspOff = (static_cast<uint32_t>(req.size()) + 7u) & ~3u;
    uint8_t* rspPtr = handle_->ion_sbuffer + rspOff;
    const uint32_t rspCap = kQseeBufSize - rspOff;

    const int rc = sendCmd_(handle_, handle_->ion_sbuffer, sendLen, rspPtr, rspCap);
    if (rc != 0) {
        LOG(ERROR) << "QSEECom_send_cmd(0x" << std::hex << cmdId << std::dec << ") failed: " << rc;
        return rc;
    }
    std::memcpy(&taStatus, rspPtr, sizeof(taStatus));
    uint32_t rlen = 0;
    std::memcpy(&rlen, rspPtr + 4, sizeof(rlen));
    if (taStatus == 0 && rlen > 0 && rlen <= rspCap - 8) {
        rspOut.assign(rspPtr + 8, rspPtr + 8 + rlen);
    } else {
        rspOut.clear();
    }
    return 0;
}

::ndk::ScopedAStatus QseeGatekeeper::enroll(int32_t uid,
                                            const std::vector<uint8_t>& currentPasswordHandle,
                                            const std::vector<uint8_t>& currentPassword,
                                            const std::vector<uint8_t>& desiredPassword,
                                            GatekeeperEnrollResponse* rsp) {
    if (desiredPassword.empty()) {
        LOG(ERROR) << "enroll: desiredPassword is empty";
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    const bool hasCurrent = !currentPasswordHandle.empty() && !currentPassword.empty();
    std::vector<uint8_t> req;
    cborPutHead(req, 5, hasCurrent ? 4 : 2);
    cborPutUint(req, 3);
    cborPutUint(req, static_cast<uint32_t>(uid));
    if (hasCurrent) {
        cborPutUint(req, 5);
        cborPutBstr(req, currentPasswordHandle);
        cborPutUint(req, 7);
        cborPutBstr(req, currentPassword);
    }
    cborPutUint(req, 8);
    cborPutBstr(req, desiredPassword);

    std::vector<uint8_t> cborRsp;
    int32_t taStatus = -1;
    {
        std::lock_guard<std::mutex> lock(mu_);
        if (sendCborLocked(kCmdGkEnroll, req, cborRsp, taStatus) != 0) {
            return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
        }
    }
    if (taStatus > 0) {
        *rsp = {ERROR_RETRY_TIMEOUT, taStatus, 0, {}};
        return ndk::ScopedAStatus::ok();
    }
    if (taStatus != 0) {
        LOG(ERROR) << "enroll: keymaster64 TA error status=" << taStatus;
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    std::vector<uint8_t> handle;
    size_t pos = 0;
    uint8_t mt = 0;
    uint64_t mapLen = 0;
    if (!cborReadHead(cborRsp.data(), cborRsp.size(), pos, mt, mapLen) || mt != 5) {
        LOG(ERROR) << "enroll: malformed CBOR response";
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }
    for (uint64_t i = 0; i < mapLen; ++i) {
        uint8_t kmt = 0, vmt = 0;
        uint64_t k = 0, v = 0;
        if (!cborReadHead(cborRsp.data(), cborRsp.size(), pos, kmt, k) ||
            !cborReadHead(cborRsp.data(), cborRsp.size(), pos, vmt, v)) {
            return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
        }
        if (vmt == 2 || vmt == 3) {
            if (pos + v > cborRsp.size()) {
                return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
            }
            if (k == 6 && vmt == 2) {
                handle.assign(cborRsp.data() + pos, cborRsp.data() + pos + v);
            }
            pos += v;
        }
    }
    if (handle.size() < 9) {
        LOG(ERROR) << "enroll: invalid enrolled handle size=" << handle.size();
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    // password_handle_t: uint8_t version (off 0), uint64_t user_id (off 1..8)
    int64_t secureUid = 0;
    std::memcpy(&secureUid, handle.data() + 1, sizeof(secureUid));
    *rsp = {STATUS_OK, 0, secureUid, std::move(handle)};
    return ndk::ScopedAStatus::ok();
}

::ndk::ScopedAStatus QseeGatekeeper::verify(int32_t uid, int64_t challenge,
                                            const std::vector<uint8_t>& enrolledPasswordHandle,
                                            const std::vector<uint8_t>& providedPassword,
                                            GatekeeperVerifyResponse* rsp) {
    if (enrolledPasswordHandle.empty() || providedPassword.empty()) {
        LOG(ERROR) << "verify: empty handle or password";
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    std::vector<uint8_t> req;
    cborPutHead(req, 5, 4);
    cborPutUint(req, 3);
    cborPutUint(req, static_cast<uint32_t>(uid));
    cborPutUint(req, 4);
    cborPutUint(req, static_cast<uint64_t>(challenge));
    cborPutUint(req, 6);
    cborPutBstr(req, enrolledPasswordHandle);
    cborPutUint(req, 9);
    cborPutBstr(req, providedPassword);

    std::vector<uint8_t> cborRsp;
    int32_t taStatus = -1;
    {
        std::lock_guard<std::mutex> lock(mu_);
        if (sendCborLocked(kCmdGkVerify, req, cborRsp, taStatus) != 0) {
            return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
        }
    }
    if (taStatus > 0) {
        *rsp = {ERROR_RETRY_TIMEOUT, taStatus, {}};
        return ndk::ScopedAStatus::ok();
    }
    if (taStatus != 0) {
        LOG(WARNING) << "verify: keymaster64 TA rejected password status=" << taStatus;
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    size_t pos = 0;
    uint8_t mt = 0;
    uint64_t mapLen = 0;
    if (!cborReadHead(cborRsp.data(), cborRsp.size(), pos, mt, mapLen) || mt != 5) {
        LOG(ERROR) << "verify: malformed CBOR response";
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }

    *rsp = {STATUS_OK, 0, {}};
    auto& hat = rsp->hardwareAuthToken;
    bool hasMac = false;

    for (uint64_t i = 0; i < mapLen; ++i) {
        uint8_t kmt = 0, vmt = 0;
        uint64_t k = 0, v = 0;
        if (!cborReadHead(cborRsp.data(), cborRsp.size(), pos, kmt, k) ||
            !cborReadHead(cborRsp.data(), cborRsp.size(), pos, vmt, v)) {
            return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
        }
        if (vmt == 0) {
            switch (k) {
                case 4:  hat.challenge = static_cast<int64_t>(v); break;
                case 12: hat.userId = static_cast<int64_t>(v); break;
                case 13: hat.authenticatorId = static_cast<int64_t>(v); break;
                case 14:
                    hat.authenticatorType = static_cast<
                            android::hardware::security::keymint::HardwareAuthenticatorType>(
                            be32toh(static_cast<uint32_t>(v)));
                    break;
                case 15:
                    hat.timestamp.milliSeconds = static_cast<int64_t>(be64toh(v));
                    break;
                default: break;
            }
        } else if (vmt == 2 || vmt == 3) {
            if (pos + v > cborRsp.size()) {
                return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
            }
            if (k == 16 && vmt == 2 && v == 32) {
                hat.mac.assign(cborRsp.data() + pos, cborRsp.data() + pos + v);
                hasMac = true;
            }
            pos += v;
        }
    }
    if (!hasMac) {
        LOG(ERROR) << "verify: missing 32-byte HMAC in keymaster64 response";
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }
    return ndk::ScopedAStatus::ok();
}

::ndk::ScopedAStatus QseeGatekeeper::deleteUser(int32_t uid) {
    std::vector<uint8_t> req;
    cborPutHead(req, 5, 1);
    cborPutUint(req, 3);
    cborPutUint(req, static_cast<uint32_t>(uid));

    std::vector<uint8_t> cborRsp;
    int32_t taStatus = -1;
    std::lock_guard<std::mutex> lock(mu_);
    if (sendCborLocked(kCmdGkDeleteUser, req, cborRsp, taStatus) != 0 || taStatus != 0) {
        LOG(ERROR) << "deleteUser(" << uid << ") failed: taStatus=" << taStatus;
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }
    return ndk::ScopedAStatus::ok();
}

::ndk::ScopedAStatus QseeGatekeeper::deleteAllUsers() {
    std::vector<uint8_t> req;
    std::vector<uint8_t> cborRsp;
    int32_t taStatus = -1;
    std::lock_guard<std::mutex> lock(mu_);
    if (sendCborLocked(kCmdGkDeleteAllUsers, req, cborRsp, taStatus) != 0 || taStatus != 0) {
        LOG(ERROR) << "deleteAllUsers failed: taStatus=" << taStatus;
        return ndk::ScopedAStatus(AStatus_fromServiceSpecificError(ERROR_GENERAL_FAILURE));
    }
    return ndk::ScopedAStatus::ok();
}

}  // namespace aidl::android::hardware::gatekeeper
