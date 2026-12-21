// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCCamMain"

#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <log/log.h>

#include "CameraProvider.h"

int main() {
    ABinderProcess_setThreadPoolMaxThreadCount(6);
    ABinderProcess_startThreadPool();

    auto provider = ndk::SharedRefBase::make<tb371fc::camera::Tb371fcCameraProvider>();
    const std::string instance =
        std::string(tb371fc::camera::Tb371fcCameraProvider::descriptor) + "/internal/0";
    binder_status_t status =
        AServiceManager_addService(provider->asBinder().get(), instance.c_str());
    if (status != STATUS_OK) {
        ALOGE("Failed to register %s: %d", instance.c_str(), status);
        return 1;
    }
    ALOGI("Registered %s", instance.c_str());
    ABinderProcess_joinThreadPool();
    return 0;
}
