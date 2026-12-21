#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. dri_screen.c allow_rgb10 ==="
sed -n '355,440p' "$W/external/mesa3d/src/gallium/frontends/dri/dri_screen.c"
echo "=== 2. platform_android.c droid_add_configs_for_visuals ==="
grep -n -A 45 'droid_add_configs_for_visuals' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 90
echo "=== 3. platform_android.c get_native_buffer / format_map / RGB10 ==="
grep -n -C 3 'PIXEL_FORMAT_RGBA\|HAL_PIXEL_FORMAT\|ABGR210\|2101010\|101010\|RGBX_8888' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 70
echo "=== 4. minigbm msm.c supported formats ==="
grep -n -A 35 'msm_bo_create\|DRM_FORMAT_' "$W/external/minigbm/msm.c" | head -n 55
echo "=== 5. a650 storage_8bit in mesa3d ==="
grep -rn 'storage_8bit' "$W/external/mesa3d/src/freedreno/" | head -n 20
echo "=== 6. check platform_android.c native_window format mapping ==="
grep -n 'config_attrs\|EGL_NATIVE_VISUAL_ID\|rgb10\|allow_rgb10\|r10g10b10' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" "$W/external/mesa3d/src/egl/drivers/dri2/egl_dri2.c" | head -n 40
