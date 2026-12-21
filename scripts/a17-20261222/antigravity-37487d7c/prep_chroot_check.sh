#!/bin/sh
set -eu
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
SF_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sf.patch
HWUI_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/perf/hwui-01-reset-reused-frame-info.patch
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes

cp "$SF_PATCH" "$CHROOT/tmp/sf.patch"
cp "$HWUI_PATCH" "$CHROOT/tmp/hwui.patch"
cp "$OUT/v4l2_probe.c" "$CHROOT/tmp/v4l2_probe.c"

chroot "$CHROOT" /bin/bash -c '
set -euo pipefail
echo "=== 1. GIT APPLY --CHECK (CHROOT) ==="
git -C /work/frameworks/native apply --check /tmp/sf.patch && echo "SF_PATCH_CLEAN_APPLY" || echo "SF_PATCH_CONFLICT"
git -C /work/frameworks/base apply --check /tmp/hwui.patch && echo "HWUI_PATCH_CLEAN_APPLY" || echo "HWUI_PATCH_CONFLICT"

echo "=== 2. FIND EXACT LIBHWUI & SF TARGETS ==="
grep -oE "out/soong/\.intermediates/frameworks/base/libs/hwui/libhwui/[^ :]+\.so" /work/out/soong/build.tb371fc.ninja | sort -u | head -n 10 || true
grep -oE "out/target/product/tb371fc/system/lib64/libhwui\.so" /work/out/soong/build.tb371fc.ninja | sort -u | head -n 5 || true
grep -oE "out/soong/\.intermediates/frameworks/native/services/surfaceflinger/[^ :]*RenderSurfaceTest[^ :]*" /work/out/soong/build.tb371fc.ninja | sort -u | head -n 6 || true
ls -la /work/out/soong/.intermediates/frameworks/base/libs/hwui/libhwui/ 2>&1 || true

echo "=== 3. CHECK V4L2_CODEC2 ENCODER FILES ==="
grep -rn "H264\|VP8\|VP9\|HEVC" /work/external/v4l2_codec2/v4l2/V4L2ComponentStore.cpp /work/external/v4l2_codec2/v4l2/V4L2ComponentCommon.cpp /work/external/v4l2_codec2/v4l2/V4L2Encoder.cpp | head -n 40

echo "=== 4. CHECK MESA3D EGL 10-BIT CONFIG FILTERING (#17) ==="
grep -rn "A2R10G10B10\|A2B10G10R10\|R10G10B10A2\|RGBA_1010102\|HAL_PIXEL_FORMAT_RGBA_1010102\|ten_bit\|enable_10bit\|p010" /work/external/mesa3d/src/egl/drivers/dri2/platform_android.c /work/external/mesa3d/src/egl/drivers/dri2/egl_dri2.c /work/external/mesa3d/src/gallium/frontends/dri/dri_screen.c 2>/dev/null | head -n 50 || true

echo "=== 5. COMPILE V4L2_PROBE FOR ANDROID ARM64 ==="
CC=$(ls -d /work/prebuilts/clang/host/linux-x86/clang-r*/bin/clang | sort | tail -n 1)
# Check bionic headers/libs in out/soong or prebuilts
ls -d /work/out/soong/ndk/* /work/prebuilts/gcc/linux-x86/aarch64/* /work/prebuilts/runtime/mainline/* 2>/dev/null | head -n 15 || true
ls -la /work/bionic/libc/kernel/uapi/linux/videodev2.h /work/bionic/libc/kernel/uapi/linux/v4l2-controls.h 2>&1 || true
find /work/out/soong/.intermediates/bionic -maxdepth 3 -name "*crtbegin*" 2>/dev/null | head -n 10 || true
'
rm -f "$CHROOT/tmp/sf.patch" "$CHROOT/tmp/hwui.patch" "$CHROOT/tmp/v4l2_probe.c"
