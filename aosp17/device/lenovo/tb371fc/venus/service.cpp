// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCCodec2"

#include <android-base/logging.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <codec2/aidl/ComponentStore.h>
#include <minijail.h>
#include <v4l2_codec2/v4l2/V4L2ComponentStore.h>

#include <csignal>
#include <cstdlib>
#include <string>

int main() {
    constexpr auto kPolicy = "/vendor/etc/seccomp_policy/android.hardware.media.c2-default-seccomp_policy";
    constexpr auto kExtraPolicy = "/vendor/etc/seccomp_policy/android.hardware.media.c2-extended-seccomp_policy";
    std::signal(SIGPIPE, SIG_IGN);
    android::SetUpMinijail(kPolicy, kExtraPolicy);

    using ::aidl::android::hardware::media::c2::IComponentStore;
    using ::aidl::android::hardware::media::c2::utils::ComponentStore;
    ABinderProcess_setThreadPoolMaxThreadCount(8);
    ABinderProcess_startThreadPool();

    auto implementation = android::V4L2ComponentStore::Create();
    if (!implementation) {
        LOG(ERROR) << "Could not create the V4L2 component store";
        return EXIT_FAILURE;
    }

    auto store = ndk::SharedRefBase::make<ComponentStore>(implementation);
    const std::string instance = std::string(IComponentStore::descriptor) + "/default";
    const auto status = AServiceManager_addService(store->asBinder().get(), instance.c_str());
    if (status != EX_NONE) {
        LOG(ERROR) << "Could not register " << instance << ": " << status;
        return EXIT_FAILURE;
    }

    ABinderProcess_joinThreadPool();
    return EXIT_FAILURE;
}
