#!/bin/sh
set -eu
echo "=== 1. CHECK mesa-qpr2 platform_android.c & base-build ==="
ls -la /var/tmp/gpu17-1221-fc-r5/
echo "--- base-build libEGL_mesa.so? ---"
find /var/tmp/gpu17-1221-fc-r5/base-build -name '*.so' 2>/dev/null | head -n 20 || true
echo "--- mesa-qpr2 vs mesa3d platform_android.c ---"
diff -u /var/tmp/gpu17-1221-fc-r5/mesa-qpr2/src/egl/drivers/dri2/platform_android.c /var/tmp/role47-01a293b9/ubuntu/work/external/mesa3d/src/egl/drivers/dri2/platform_android.c | head -n 40 || true
echo "--- mesa-qpr2 dri2_add_config RGB10 / FP16 ---"
grep -n -C 5 'DRI_CONF_ALLOW_RGB10_CONFIGS\|allow_rgb10_configs' /var/tmp/gpu17-1221-fc-r5/mesa-qpr2/src/gallium/frontends/dri/ /var/tmp/role47-01a293b9/ubuntu/work/external/mesa3d/src/gallium/frontends/dri/ -r 2>/dev/null | head -n 20 || true
grep -n 'EGL_BAD_CONFIG\|r10g10b10\|rgba_masks\|1010102\|FP16\|fp16\|pixel_format_float' /var/tmp/gpu17-1221-fc-r5/mesa-qpr2/src/egl/drivers/dri2/egl_dri2.c /var/tmp/gpu17-1221-fc-r5/mesa-qpr2/src/egl/drivers/dri2/platform_android.c | head -n 40 || true
echo "--- check meson options of base-build ---"
python3 -c '
import json, os
p="/var/tmp/gpu17-1221-fc-r5/base-build/meson-info/intro-buildoptions.json"
if os.path.exists(p):
    for o in json.load(open(p)):
        if o["name"] in ("platforms","gallium-drivers","vulkan-drivers","egl","gles1","gles2","android-libbacktrace","platform-sdk-version","android-strict"):
            print(o["name"], "=", o["value"])
'
echo "--- check how vendor_a libEGL_mesa.so relates to external/mesa3d ---"
grep -rn 'platform_android\|HAL_PIXEL_FORMAT_RGBA_1010102' /var/tmp/role47-01a293b9/ubuntu/work/external/mesa3d/src/egl/main/ | head -n 20 || true
grep -rn 'DRI_LOADER_CAP_RGBA_ORDERING' /var/tmp/role47-01a293b9/ubuntu/work/external/mesa3d/src/egl/ | head -n 10 || true
