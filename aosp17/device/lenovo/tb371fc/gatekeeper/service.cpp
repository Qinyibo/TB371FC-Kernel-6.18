// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "android.hardware.gatekeeper-service.tb371fc"

#include <android-base/logging.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>

#include "QseeGatekeeper.h"

using aidl::android::hardware::gatekeeper::QseeGatekeeper;

int main(int, char** argv) {
    ::android::base::InitLogging(argv, ::android::base::KernelLogger);
    ABinderProcess_setThreadPoolMaxThreadCount(0);

    auto gatekeeper = ndk::SharedRefBase::make<QseeGatekeeper>();
    if (!gatekeeper->init()) {
        LOG(FATAL) << "Failed to initialize QSEE keymaster64 Gatekeeper";
        return 1;
    }

    const std::string instance = std::string(QseeGatekeeper::descriptor) + "/default";
    binder_status_t status =
            AServiceManager_addService(gatekeeper->asBinder().get(), instance.c_str());
    CHECK_EQ(status, STATUS_OK);

    LOG(INFO) << "Registered " << instance;
    ABinderProcess_joinThreadPool();
    return -1;
}
