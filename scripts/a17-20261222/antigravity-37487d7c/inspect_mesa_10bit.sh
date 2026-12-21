#!/bin/sh
set -eu
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
ST_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/st2094-40-system.patch
SF_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sf.patch

echo "=== 1. CHECK ST2094-40 PATCH + SF PATCH TOGETHER ==="
grep -E '^\+\+\+ ' "$ST_PATCH" "$SF_PATCH"

echo "=== 2. INSPECT MESA3D ANDROID EGL VISUALS / 10-BIT (#17) ==="
sed -n '310,360p' "$W/external/mesa3d/src/gallium/frontends/dri/dri_screen.c"
echo "--- platform_android.c droid_add_configs_for_visuals ---"
grep -n 'visuals\|R10G10B10\|B10G10R10\|101010\|RGBA_1010102\|format_map\|RGBA_8888' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 60
echo "--- dri2_add_config in egl_dri2.c ---"
grep -n 'rgba_shifts\|A2B10\|A2R10\|R10G10B10\|B10G10R10\|RGBA_1010102' "$W/external/mesa3d/src/egl/drivers/dri2/egl_dri2.c" | head -n 40
echo "--- mesa3d android_visuals / native_format ---"
grep -rn 'HAL_PIXEL_FORMAT_RGBA_1010102\|R10G10B10A2' "$W/external/mesa3d/src/egl/" "$W/external/mesa3d/src/gallium/frontends/dri/" | head -n 40
echo "--- freedreno is_format_supported / R10G10B10A2 ---"
grep -rn 'R10G10B10A2\|B10G10R10A2' "$W/src/" "$W/external/mesa3d/src/gallium/drivers/freedreno/" 2>/dev/null | head -n 30 || true
echo "--- mesa3d tu_device.cc optimalBufferCopy ---"
grep -rn 'optimalBufferCopy' "$W/external/mesa3d/src/freedreno/vulkan/" | head -n 20 || true
echo "--- mesa3d android 15/16/17 extensions check ---"
grep -rn 'storageBuffer8BitAccess\|shaderFloat16\|vertexAttributeInstanceRate' "$W/external/mesa3d/src/freedreno/vulkan/tu_device.cc" | head -n 20 || true
echo "--- minigbm msm.c 10-bit ---"
grep -rn 'ABGR2101010\|ARGB2101010\|RGBA_1010102\|101010' "$W/external/minigbm/" 2>/dev/null | head -n 25 || true
echo "--- gralloc / vendor mesa version check ---"
git -C "$W/external/mesa3d" log -n 3 --oneline 2>/dev/null || chroot "$CHROOT" git -C /work/external/mesa3d log -n 3 --oneline 2>/dev/null || true
