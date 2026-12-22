set -eu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
T=/var/tmp/powerv2-37487d7c
U=/var/tmp/role47-01a293b9/ubuntu
G=/var/tmp/gpu17-1221-fc-r5
unshare -m --propagation private sh -eu -c "
mkdir -p '$U/tmp/pv2' '$U/tmp/g17'
mount --bind '$T' '$U/tmp/pv2'
mount --bind '$G' '$U/tmp/g17'
mount -o remount,bind,ro '$U/tmp/g17'
mount --bind '$S' '$U/input'
mount -o remount,bind,ro '$U/input'
chroot '$U' /bin/sh -eu -c '
export LD_LIBRARY_PATH=/tmp/g17/tools
CLANG=/work/prebuilts/clang/host/linux-x86/clang-r547379/bin/clang++
SYS=/tmp/g17/nd30/sysroot
GEN=/work/out/soong/.intermediates/hardware/interfaces
\"\$CLANG\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -std=c++20 -O2 -Wall -fPIE -fno-exceptions -fno-rtti \
  -nostdinc++ -isystem /work/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1 \
  -D_LIBCPP_ABI_NAMESPACE=__1 -D_LIBCPP_ABI_VERSION=1 -D__ANDROID_VENDOR__ -DANDROID_STRICT \
  -I\"\$GEN/power/aidl/android.hardware.power-V7-ndk-source/gen/include\" \
  -I\"\$GEN/common/aidl/android.hardware.common-V2-ndk-source/gen/include\" \
  -I\"\$GEN/common/fmq/aidl/android.hardware.common.fmq-V1-ndk-source/gen/include\" \
  -I/work/frameworks/native/libs/binder/ndk/include_cpp \
  -I/work/frameworks/native/libs/binder/ndk/include_ndk \
  -I/work/frameworks/native/libs/binder/ndk/include_platform \
  -I/work/frameworks/native/libs/binder/include \
  -I/work/system/core/libutils/include \
  -I/work/system/core/libsystem/include \
  -I/work/system/libbase/include \
  -I/work/system/logging/liblog/include \
  -I/work/system/core/libcutils/include \
  /input/power_v2_probe.cpp \
  -fuse-ld=lld -pie -nostdlib++ -Wl,-z,max-page-size=16384 \
  -L/tmp/pv2/libs \
  -l:android.hardware.power-V7-ndk.so -lbinder_ndk -lc++ -lc -lm -ldl \
  -o /tmp/pv2/power_v2_probe
'
"
cp "$T/power_v2_probe" "$S/power_v2_probe"
ls -la "$S/power_v2_probe"
echo PROBE_BUILT