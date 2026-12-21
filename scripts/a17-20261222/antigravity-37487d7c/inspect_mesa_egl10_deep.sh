#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. platform_android.c:780-870 ==="
sed -n '780,870p' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c"
echo "=== 2. platform_android.c droid_create_window_surface & queryBufferAge / format map ==="
grep -n -C 2 'HAL_PIXEL_FORMAT_RGBA_1010102\|HAL_PIXEL_FORMAT_RGBA_FP16\|get_format\|native_format\|EGL_GL_COLORSPACE\|KHR_gl_colorspace\|ext_pixel_format_float' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 45 || true
echo "=== 3. allow_rgb10_configs default ==="
grep -rn 'allow_rgb10_configs' "$W/external/mesa3d/src/" | head -n 20
echo "=== 4. platform_android.c native_window format switch (1010102?) ==="
grep -n -C 5 'HAL_PIXEL_FORMAT_RGBA_8888' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 45
echo "=== 5. mesa3d android build targets & ninja ==="
grep -oE 'out/soong/\.intermediates/external/mesa3d/[^ :]+\.so' "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | sort -u | head -n 25 || true
echo "=== 6. A650 in freedreno_devices.py ==="
grep -n -B 5 -A 25 '650' "$W/external/mesa3d/src/freedreno/common/freedreno_devices.py" | head -n 40
echo "=== 7. check storage_8bit on a6xx ==="
grep -n -B 2 -A 8 'a6xx_gen3\|a6xx_gen4\|A650\|storage_8bit' "$W/external/mesa3d/src/freedreno/common/freedreno_devices.py" | head -n 40
