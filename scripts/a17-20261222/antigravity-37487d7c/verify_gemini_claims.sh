#!/bin/sh
set -eu
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
V09_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay/TB371FCFramework.apk
V08_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay/live.apk

echo "=== 1. CHECK SIGNED V09 APK ZIPALIGN & IDMAP2 BEHAVIOR ==="
cp "$V09_APK" "$CHROOT/tmp/chk_v09.apk"
cp "$V08_APK" "$CHROOT/tmp/chk_v08.apk"
chroot "$CHROOT" /bin/bash -c '
set -e
export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
echo "--- zipalign check SIGNED V09 ---"
/work/out/host/linux-x86/bin/zipalign -c -v 4 /tmp/chk_v09.apk || true
echo "--- zipalign check LIVE V08 ---"
/work/out/host/linux-x86/bin/zipalign -c -v 4 /tmp/chk_v08.apk || true
echo "--- idmap2 source check for cross-ref in overlay ---"
grep -n -C 3 "TYPE_REFERENCE\|ResolveReference\|overlay" /work/frameworks/base/cmds/idmap2/libidmap2/ResourceMapping.cpp 2>/dev/null | head -n 30 || true
'
rm -f "$CHROOT/tmp/chk_v09.apk" "$CHROOT/tmp/chk_v08.apk"

echo "=== 2. #16 WHERE DO debug.sf.*.duration COME FROM? ==="
grep -rn "use_phase_offsets_as_durations\|late\.app\.duration\|12888888\|8500000\|earlyGl" "$W/device/lenovo/tb371fc/" 2>/dev/null || true

echo "=== 3. #17 MESA-QPR2 platform_android.c & dri_screen.c & os_file.c ==="
MESA=/var/tmp/gpu17-1221-fc-r5/mesa-qpr2
grep -n -C 5 "HAL_PIXEL_FORMAT_RGBA_1010102\|RGBA_1010102\|ABGR2101010\|RGBA_FP16\|ABGR16161616F" \
  "$MESA/src/egl/drivers/dri2/platform_android.c" "$MESA/src/util/u_gralloc/"*.c 2>/dev/null | head -n 45 || true
echo "--- allow_rgb10_configs default in mesa-qpr2 ---"
grep -rn "ALLOW_RGB10_CONFIGS" "$MESA/src/" | head -n 20 || true
echo "--- dri_loader_get_cap in platform_android.c ---"
grep -n -A 18 "droid_get_capability" "$MESA/src/egl/drivers/dri2/platform_android.c" || true
echo "--- os_file.c F_DUPFD_QUERY ---"
grep -n -C 4 "F_DUPFD_QUERY\|KCMP" "$MESA/src/util/os_file.c" || true
echo "--- optimalBufferCopy in mesa-qpr2 tu_device.cc ---"
grep -n -B 2 -A 5 "optimalBufferCopy" "$MESA/src/freedreno/vulkan/tu_device.cc" || true
echo "--- egl-base.so vs V08 libEGL_mesa.so ---"
ls -la /var/tmp/gpu17-1221-fc-r5/egl-base.so /var/tmp/gpu17-1221-fc-r5/eglstep.sh 2>/dev/null || true
cat /var/tmp/gpu17-1221-fc-r5/eglstep.sh 2>/dev/null || true

echo "=== 4. #19/#20 v4l2_codec2 EXACT ENCODER & TEARDOWN AUDIT ==="
V4=$W/external/v4l2_codec2
grep -n "kHEVC\|HEVC" "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2ComponentCommon.h" "$V4/common/include/v4l2_codec2/common/VideoTypes.h" "$V4/components/EncodeInterface.cpp" "$V4/components/EncodeComponent.cpp" "$V4/v4l2/V4L2Device.cpp" 2>/dev/null | head -n 40 || true
echo "--- V4L2Encoder.cpp teardown lines 80-115, 370-405, 1045-1085 ---"
sed -n '80,115p' "$V4/v4l2/V4L2Encoder.cpp"
echo "---"
sed -n '370,405p' "$V4/v4l2/V4L2Encoder.cpp"
echo "---"
sed -n '1045,1085p' "$V4/v4l2/V4L2Encoder.cpp"

echo "=== 5. CHECK IF ACK 6.18.65 KERNEL SOURCE IS ON DISK (EXCLUDING D:) ==="
ls -d /var/tmp/*ack* /var/tmp/*linux* /var/tmp/*6.18* /root/*linux* /mnt/e/TB371FC-Repair-1219/*kernel* "$W/kernel"* 2>/dev/null || true
