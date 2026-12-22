#!/bin/bash
set -eu -o pipefail
U=/var/tmp/role47-01a293b9/ubuntu
W=$U/work
T=/var/tmp/hall-multihal
V=/root/originos6/target/vendor_v18/lib64
G=/var/tmp/gpu17-1221-fc-r5
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/v23-hall

mkdir -p "$T/libs" "$T/gen_hidl" "$T/gen_aidl" "$T/obj" "$OUT"

# 1. Stage exact vendor/system shared libs matching vendor_v18 multihal NEEDED
for s in \
  android.hardware.sensors@1.0.so \
  android.hardware.sensors@2.0.so \
  android.hardware.sensors@2.1.so \
  android.hardware.sensors@2.0-ScopedWakelock.so \
  android.hardware.sensors-V3-ndk.so \
  libbase.so libcutils.so libfmq.so liblog.so libpower.so libutils.so \
  libbinder_ndk.so libhidlbase.so libc++.so; do
  if [ -f "$V/$s" ]; then
    cp "$V/$s" "$T/libs/$s"
  else
    cp "$W/out/target/product/tb371fc/system/lib64/$s" "$T/libs/$s"
  fi
done

# 2. Generate HIDL & AIDL headers in chroot (zero edits to /work)
unshare -m --propagation private sh -eu -c "
mkdir -p '$U/tmp/hm' '$U/tmp/g17'
mount --bind '$T' '$U/tmp/hm'
mount --bind '$G' '$U/tmp/g17'
mount -o remount,bind,ro '$U/tmp/g17'
chroot '$U' /bin/sh -eu -c '
export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64:/tmp/g17/tools
HIDL=/work/out/host/linux-x86/bin/hidl-gen
AIDL=/work/out/host/linux-x86/bin/aidl

echo \"=== hidl-gen ===\"
for pkg in \
  android.hidl.base@1.0 \
  android.hidl.manager@1.0 \
  android.hardware.sensors@1.0 \
  android.hardware.sensors@2.0 \
  android.hardware.sensors@2.1; do
  \"\$HIDL\" -o /tmp/hm/gen_hidl -Lc++-headers \
    -r android.hardware:/work/hardware/interfaces \
    -r android.hidl:/work/system/libhidl/transport \
    \"\$pkg\"
done

echo \"=== aidl ===\"
H_SENS=\$(head -n1 /work/hardware/interfaces/sensors/aidl/aidl_api/android.hardware.sensors/3/.hash)
H_COMM=\$(head -n1 /work/hardware/interfaces/common/aidl/aidl_api/android.hardware.common/2/.hash)
H_FMQ=\$(head -n1 /work/hardware/interfaces/common/fmq/aidl/aidl_api/android.hardware.common.fmq/1/.hash)
\"\$AIDL\" --lang=ndk --structured --stability=vintf --version=3 --hash=\"\$H_SENS\" \
  --include=/work/hardware/interfaces/sensors/aidl/aidl_api/android.hardware.sensors/3 \
  --include=/work/hardware/interfaces/common/aidl/aidl_api/android.hardware.common/2 \
  --include=/work/hardware/interfaces/common/fmq/aidl/aidl_api/android.hardware.common.fmq/1 \
  --header_out=/tmp/hm/gen_aidl/include \
  --out=/tmp/hm/gen_aidl/src \
  /work/hardware/interfaces/sensors/aidl/aidl_api/android.hardware.sensors/3/android/hardware/sensors/*.aidl
\"\$AIDL\" --lang=ndk --structured --stability=vintf --version=2 --hash=\"\$H_COMM\" \
  --include=/work/hardware/interfaces/common/aidl/aidl_api/android.hardware.common/2 \
  --header_out=/tmp/hm/gen_aidl/include \
  --out=/tmp/hm/gen_aidl/src \
  /work/hardware/interfaces/common/aidl/aidl_api/android.hardware.common/2/android/hardware/common/*.aidl
\"\$AIDL\" --lang=ndk --structured --stability=vintf --version=1 --hash=\"\$H_FMQ\" \
  --include=/work/hardware/interfaces/common/fmq/aidl/aidl_api/android.hardware.common.fmq/1 \
  --include=/work/hardware/interfaces/common/aidl/aidl_api/android.hardware.common/2 \
  --header_out=/tmp/hm/gen_aidl/include \
  --out=/tmp/hm/gen_aidl/src \
  /work/hardware/interfaces/common/fmq/aidl/aidl_api/android.hardware.common.fmq/1/android/hardware/common/fmq/*.aidl

echo \"=== clang++ compile ===\"
CLANG=/work/prebuilts/clang/host/linux-x86/clang-r547379/bin/clang++
SYS=/tmp/g17/nd30/sysroot
FLAGS=\"--target=aarch64-linux-android36 --sysroot=\$SYS -std=c++20 -O2 -Wall -Werror -Wno-unused-parameter -Wno-deprecated-declarations -Wno-inconsistent-missing-override -fPIE -fno-exceptions -fno-rtti -nostdinc++ -isystem /work/prebuilts/clang/host/linux-x86/clang-r547379/include/c++/v1 -D_LIBCPP_ABI_NAMESPACE=__1 -D_LIBCPP_ABI_VERSION=1 -D__ANDROID_VENDOR__ -DANDROID_STRICT -DLOG_TAG=\\\"SensorsMultiHal\\\"\"
INCS=\"
  -I/tmp/hm/patched
  -I/work/hardware/interfaces/sensors/aidl/default/multihal/include
  -I/work/hardware/interfaces/sensors/common/default/2.X/multihal/include
  -I/work/hardware/interfaces/sensors/common/utils
  -I/work/hardware/interfaces/sensors/1.0/default/include
  -I/work/hardware/interfaces/sensors/1.0/default/include/sensors
  -I/work/hardware/interfaces/sensors/common/convert/include
  -I/work/hardware/interfaces/sensors/common/convert/include/sensors
  -I/work/hardware/interfaces/common/support/include
  -I/tmp/hm/gen_hidl
  -I/tmp/hm/gen_aidl/include
  -I/work/out/soong/.intermediates/hardware/interfaces/common/aidl/android.hardware.common-V2-ndk-source/gen/include
  -I/work/out/soong/.intermediates/hardware/interfaces/common/fmq/aidl/android.hardware.common.fmq-V1-ndk-source/gen/include
  -I/work/frameworks/native/libs/binder/ndk/include_cpp
  -I/work/frameworks/native/libs/binder/ndk/include_ndk
  -I/work/frameworks/native/libs/binder/ndk/include_platform
  -I/work/frameworks/native/libs/binder/include
  -I/work/system/libfmq/include
  -I/work/system/libfmq/base
  -I/work/system/libhidl/base/include
  -I/work/system/libhidl/transport/include
  -I/work/system/libbase/include
  -I/work/system/core/libcutils/include
  -I/work/system/logging/liblog/include
  -I/work/system/core/libutils/include
  -I/work/system/core/libsystem/include
  -I/work/hardware/libhardware_legacy/include
  -I/work/hardware/libhardware/include
\"

\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/aidl/multihal/service.cpp -o /tmp/hm/obj/service.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/aidl/default/multihal/HalProxyAidl.cpp -o /tmp/hm/obj/HalProxyAidl.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/aidl/default/multihal/ConvertUtils.cpp -o /tmp/hm/obj/ConvertUtils.o
\"\$CLANG\" \$FLAGS \$INCS -c /tmp/hm/patched/HalProxy.cpp -o /tmp/hm/obj/HalProxy.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/common/default/2.X/multihal/HalProxyCallback.cpp -o /tmp/hm/obj/HalProxyCallback.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/1.0/default/convert.cpp -o /tmp/hm/obj/convert.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/sensors/common/convert/convert.cpp -o /tmp/hm/obj/common_convert.o
\"\$CLANG\" \$FLAGS \$INCS -c /work/hardware/interfaces/common/support/NativeHandle.cpp -o /tmp/hm/obj/NativeHandle.o

echo \"=== link ===\"
\"\$CLANG\" --target=aarch64-linux-android36 --sysroot=\"\$SYS\" \
  -fuse-ld=lld -pie -nostdlib++ \
  -Wl,-z,max-page-size=16384 -Wl,-z,now -Wl,-z,relro -Wl,--as-needed \
  -L/tmp/hm/libs \
  /tmp/hm/obj/service.o \
  /tmp/hm/obj/HalProxyAidl.o \
  /tmp/hm/obj/ConvertUtils.o \
  /tmp/hm/obj/HalProxy.o \
  /tmp/hm/obj/HalProxyCallback.o \
  /tmp/hm/obj/convert.o \
  /tmp/hm/obj/common_convert.o \
  /tmp/hm/obj/NativeHandle.o \
  -l:android.hardware.sensors@2.0-ScopedWakelock.so \
  -l:android.hardware.sensors@2.0.so \
  -l:android.hardware.sensors@2.1.so \
  -l:android.hardware.sensors-V3-ndk.so \
  -lbase -lcutils -lfmq -llog -lpower -lutils -lbinder_ndk -lhidlbase -lc++ -lc -lm -ldl \
  -o /tmp/hm/android.hardware.sensors-service.multihal
'
" 2>&1

cp "$T/android.hardware.sensors-service.multihal" "$OUT/android.hardware.sensors-service.multihal"

# Verify ELF alignment, NEEDED, and undefined symbols vs vendor_v18 original
python3 - "$OUT/android.hardware.sensors-service.multihal" "/root/originos6/target/vendor_v18/bin/hw/android.hardware.sensors-service.multihal" <<'PY'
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
print('NEEDED_MATCH:', sorted(nn) == sorted(no))
print('NEW_NEEDED:', nn)
print('OLD_NEEDED:', no)
print('ADDED_NEEDED:', sorted(set(nn) - set(no)))
print('REMOVED_NEEDED:', sorted(set(no) - set(nn)))
print('ADDED_UND:', sorted(un - uo))
print('REMOVED_UND:', sorted(uo - un))
assert ln and all(a >= 0x4000 for a in ln)
assert not (set(nn) - set(no)), f'unexpected new NEEDED: {set(nn) - set(no)}'
PY
sha256sum "$OUT/android.hardware.sensors-service.multihal" | tee "$OUT/SHA256SUMS"
echo 'SENSORS_HALL_BUILT_OK'
