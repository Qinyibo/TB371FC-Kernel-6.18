// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCFingerprintMain"

#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <log/log.h>

#include "Fingerprint.h"

int main() {
    ABinderProcess_setThreadPoolMaxThreadCount(4);
    ABinderProcess_startThreadPool();

    auto hal = ndk::SharedRefBase::make<tb371fc::fingerprint::Tb371fcFingerprint>();
    if (!hal->isReady()) {
        ALOGE("Goodix fingerprint HAL failed to initialize; exiting fail-fast");
        return 1;
    }

    const std::string instance =
        std::string(tb371fc::fingerprint::Tb371fcFingerprint::descriptor) + "/default";
    binder_status_t status = AServiceManager_addService(hal->asBinder().get(), instance.c_str());
    if (status != STATUS_OK) {
        ALOGE("Failed to register %s: %d", instance.c_str(), status);
        return 1;
    }
    ALOGI("Registered %s", instance.c_str());
    ABinderProcess_joinThreadPool();
    return 0;
}
