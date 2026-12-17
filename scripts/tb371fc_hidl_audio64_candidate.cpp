// SPDX-License-Identifier: Apache-2.0
// Minimal HIDL64 registration candidate for offline Android ABI testing.
#include <android/log.h>
#include <cstddef>
#include <string>
#include <type_traits>

static_assert(std::is_same_v<std::string,std::__1::string>);
static_assert(sizeof(std::string) == 24);
namespace android::hardware {
void configureRpcThreadpool(size_t, bool);
void joinRpcThreadpool();
int registerPassthroughServiceImplementation(const std::string&, const std::string&,
                                              const std::string&);
}
int main() {
    using namespace android::hardware;
    configureRpcThreadpool(16, true);
    const std::string instance("default");
    for (const char* descriptor : {"android.hardware.audio@6.0::IDevicesFactory",
                                    "android.hardware.audio.effect@6.0::IEffectsFactory"}) {
        const std::string interfaceName(descriptor);
        const int result = registerPassthroughServiceImplementation(interfaceName, interfaceName, instance);
        if (result != 0) {
            __android_log_print(ANDROID_LOG_ERROR, "TB371FC-Audio64", "register %s: %d",
                                descriptor, result);
            return 1;
        }
    }
    for (const char* optional : {
            "android.hardware.soundtrigger@2.0::ISoundTriggerHw",
            "android.hardware.bluetooth.audio@2.0::IBluetoothAudioProvidersFactory",
            "android.hardware.bluetooth.a2dp@1.0::IBluetoothAudioOffload"}) {
        const std::string interfaceName(optional);
        const int result = registerPassthroughServiceImplementation(interfaceName, interfaceName, instance);
        if (result != 0)
            __android_log_print(ANDROID_LOG_WARN, "TB371FC-Audio64", "optional %s: %d", optional, result);
    }
    joinRpcThreadpool();
    return 1;
}
