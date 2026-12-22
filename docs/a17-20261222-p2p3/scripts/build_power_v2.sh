#!/bin/bash
set -eu -o pipefail
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/power_v2
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/power-v2
T=/var/tmp/powerv2-37487d7c
U=/var/tmp/role47-01a293b9/ubuntu
L=$U/work
V=/root/originos6/target/vendor_v18/lib64
G=/var/tmp/gpu17-1221-fc-r5
mkdir -p "$OUT" "$T/libs"

# Collect exact vendor/system shared libs to match V18 NEEDED (13 libs, 0 drift)
for s in android.hardware.power-V7-ndk.so android.hardware.common-V2-ndk.so android.hardware.common.fmq-V1-ndk.so libfmq.so libcutils.so libbase.so libperfmgr.so libc++.so; do
    cp "$V/$s" "$T/libs/$s"
done
for s in libbinder_ndk.so liblog.so; do
    cp "$L/out/target/product/tb371fc/system/lib64/$s" "$T/libs/$s"
done

# Note: NDK r30 clang++ targets aarch64-linux-android36 with AOSP's own libc++ headers + vendor libc++.so
# Check whether vendor clang-r547379 or nd30 is cleaner; use nd30 with -nostdinc++ + AOSP external/libcxx/include.
# Include __config_site from AOSP if present.
LIBCXX_CFG=""
for p in \
    "$L/out/soong/.intermediates/external/libcxx/libc++_headers/gen" \
    "$L/external/libcxx/include" \
    "$L/external/libcxx/config" \
    "$L/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1"; do
    if [ -f "$p/__config_site" ]; then LIBCXX_CFG="$p"; break; fi
done
echo "LIBCXX_CFG=${LIBCXX_CFG:-none}"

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
if [ ! -x \"\$CLANG\" ]; then CLANG=/tmp/g17/nd30/bin/clang++; fi
SYS=/tmp/g17/nd30/sysroot
echo \"USING_CLANG=\$CLANG\"
\"\$CLANG\" --version | head -n 1
GEN=/work/out/soong/.intermediates/hardware/interfaces
\"\${CLANG}\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -std=c++20 -O2 -Wall -Werror -fPIE -fno-exceptions -fno-rtti \
  -nostdinc++ -isystem /work/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1 -D_LIBCPP_ABI_NAMESPACE=__1 -D_LIBCPP_ABI_VERSION=1 \
  -D__ANDROID_VENDOR__ -DANDROID_STRICT \
  -I/input \
  -I/work/hardware/google/pixel/power-libperfmgr/libperfmgr/include \
  -I\"\$GEN/power/aidl/android.hardware.power-V7-ndk-source/gen/include\" \
  -I\"\$GEN/common/aidl/android.hardware.common-V2-ndk-source/gen/include\" \
  -I\"\$GEN/common/fmq/aidl/android.hardware.common.fmq-V1-ndk-source/gen/include\" \
  -I/work/frameworks/native/libs/binder/ndk/include_cpp \
  -I/work/frameworks/native/libs/binder/ndk/include_ndk \
  -I/work/frameworks/native/libs/binder/ndk/include_platform \
  -I/work/frameworks/native/libs/binder/include \
  -I/work/system/libfmq/include \
  -I/work/system/libfmq/base \
  -I/work/system/libhidl/base/include \
  -I/work/system/libhidl/transport/include \
  -I/work/system/libbase/include \
  -I/work/system/core/libcutils/include \
  -I/work/system/logging/liblog/include \
  -I/work/system/core/libutils/include \
  -I/work/system/core/libsystem/include \
  -I/work/system/memory/libdmabufheap/include \
  -I/work/external/jsoncpp/include \
  -c /input/Power.cpp -o /tmp/pv2/Power.o
\"\${CLANG}\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -std=c++20 -O2 -Wall -Werror -fPIE -fno-exceptions -fno-rtti \
  -nostdinc++ -isystem /work/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1 -D_LIBCPP_ABI_NAMESPACE=__1 -D_LIBCPP_ABI_VERSION=1 \
  -D__ANDROID_VENDOR__ -DANDROID_STRICT \
  -I/input \
  -I/work/hardware/google/pixel/power-libperfmgr/libperfmgr/include \
  -I\"\$GEN/power/aidl/android.hardware.power-V7-ndk-source/gen/include\" \
  -I\"\$GEN/common/aidl/android.hardware.common-V2-ndk-source/gen/include\" \
  -I\"\$GEN/common/fmq/aidl/android.hardware.common.fmq-V1-ndk-source/gen/include\" \
  -I/work/frameworks/native/libs/binder/ndk/include_cpp \
  -I/work/frameworks/native/libs/binder/ndk/include_ndk \
  -I/work/frameworks/native/libs/binder/ndk/include_platform \
  -I/work/frameworks/native/libs/binder/include \
  -I/work/system/libfmq/include \
  -I/work/system/libfmq/base \
  -I/work/system/libhidl/base/include \
  -I/work/system/libhidl/transport/include \
  -I/work/system/libbase/include \
  -I/work/system/core/libcutils/include \
  -I/work/system/logging/liblog/include \
  -I/work/system/core/libutils/include \
  -I/work/system/core/libsystem/include \
  -I/work/system/memory/libdmabufheap/include \
  -I/work/external/jsoncpp/include \
  -c /input/PerfHints.cpp -o /tmp/pv2/PerfHints.o
\"\${CLANG}\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -std=c++20 -O2 -Wall -Werror -fPIE -fno-exceptions -fno-rtti \
  -nostdinc++ -isystem /work/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1 -D_LIBCPP_ABI_NAMESPACE=__1 -D_LIBCPP_ABI_VERSION=1 \
  -D__ANDROID_VENDOR__ -DANDROID_STRICT \
  -I/input \
  -I/work/hardware/google/pixel/power-libperfmgr/libperfmgr/include \
  -I\"\$GEN/power/aidl/android.hardware.power-V7-ndk-source/gen/include\" \
  -I\"\$GEN/common/aidl/android.hardware.common-V2-ndk-source/gen/include\" \
  -I\"\$GEN/common/fmq/aidl/android.hardware.common.fmq-V1-ndk-source/gen/include\" \
  -I/work/frameworks/native/libs/binder/ndk/include_cpp \
  -I/work/frameworks/native/libs/binder/ndk/include_ndk \
  -I/work/frameworks/native/libs/binder/ndk/include_platform \
  -I/work/frameworks/native/libs/binder/include \
  -I/work/system/libfmq/include \
  -I/work/system/libfmq/base \
  -I/work/system/libhidl/base/include \
  -I/work/system/libhidl/transport/include \
  -I/work/system/libbase/include \
  -I/work/system/core/libcutils/include \
  -I/work/system/logging/liblog/include \
  -I/work/system/core/libutils/include \
  -I/work/system/core/libsystem/include \
  -I/work/system/memory/libdmabufheap/include \
  -I/work/external/jsoncpp/include \
  -c /input/Sessions.cpp -o /tmp/pv2/Sessions.o
\"\${CLANG}\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -fuse-ld=lld -pie -nostdlib++ \
  -Wl,-z,max-page-size=16384 -Wl,-z,now -Wl,-z,relro -Wl,--as-needed \
  -L/tmp/pv2/libs \
  /tmp/pv2/Power.o /tmp/pv2/PerfHints.o /tmp/pv2/Sessions.o \
  -l:android.hardware.power-V7-ndk.so -l:android.hardware.common-V2-ndk.so -l:android.hardware.common.fmq-V1-ndk.so \
  -lbinder_ndk -llog -lfmq -lcutils -lbase -lperfmgr -lc++ -lc -lm -ldl \
  -o /tmp/pv2/android.hardware.power-service.tb371fc
'
" 2>&1
cp "$T/android.hardware.power-service.tb371fc" "$OUT/android.hardware.power-service.tb371fc"
cp "$S/powerhint.json" "$S/power.tb371fc.rc" "$OUT/"
python3 - "$OUT/android.hardware.power-service.tb371fc" "/root/originos6/target/vendor_v18/bin/hw/android.hardware.power-service.tb371fc" <<'PY'
import re, subprocess, sys
def info(p):
    ph = subprocess.check_output(['readelf', '-lW', p], text=True)
    loads = [int(m.group(1), 16) for m in re.finditer(r'^\s*LOAD\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+0x([0-9a-f]+)', ph, re.M)]
    dyn = subprocess.check_output(['readelf', '-d', p], text=True)
    needed = re.findall(r'Shared library: \[([^\]]+)\]', dyn)
    nm = subprocess.check_output(['nm', '-D', '--undefined-only', p], text=True)
    und = {l.split()[-1] for l in nm.splitlines() if l.strip()}
    return loads, needed, und
ln, nn, un = info(sys.argv[1])
lo, no, uo = info(sys.argv[2])
print('NEW_LOAD_ALIGN:', [hex(x) for x in ln])
print('NEEDED_MATCH:', sorted(nn) == sorted(no), 'new=', nn, 'old=', no)
print('ADDED_UND:', sorted(un - uo))
print('REMOVED_UND:', sorted(uo - un))
assert ln and all(a >= 0x4000 for a in ln)
PY
sha256sum "$OUT/android.hardware.power-service.tb371fc" "$OUT/powerhint.json" "$OUT/power.tb371fc.rc" | tee "$OUT/SHA256SUMS"
echo POWER_V2_BUILT
