#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. dri_screen.c allow_rgb10_configs in gallium/auxiliary/pipe-loader or driconf ==="
grep -rn 'allow_rgb10_configs' "$W/external/mesa3d/src/gallium/" "$W/external/mesa3d/src/util/" "$W/external/mesa3d/src/egl/" | head -n 20
sed -n '360,378p' "$W/external/mesa3d/src/util/00-mesa-defaults.conf"
echo "---"
sed -n '450,468p' "$W/external/mesa3d/src/util/00-mesa-defaults.conf"
echo "=== 2. platform_android.c get_format / hal_format / ABGR2101010 / XBGR2101010 ==="
grep -n -C 3 'HAL_PIXEL_FORMAT_\|DRM_FORMAT_\|PIPE_FORMAT_' "$W/external/mesa3d/src/egl/drivers/dri2/platform_android.c" | head -n 65
echo "=== 3. Check where Mesa3D/libEGL_mesa.so was built (meson?) ==="
find /var/tmp /mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17 /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6 -maxdepth 3 -name 'meson.build' -o -name 'libEGL_mesa*' -o -name 'build.ninja' 2>/dev/null | head -n 20 || true
echo "=== 4. Check a6xx R10G10B10A2 format support in freedreno ==="
grep -n 'R10G10B10A2_UNORM\|B10G10R10A2_UNORM' "$W/external/mesa3d/src/gallium/drivers/freedreno/a6xx/fd6_format.cc" "$W/external/mesa3d/src/freedreno/fdl/fd6_format_table.c" 2>/dev/null || true
