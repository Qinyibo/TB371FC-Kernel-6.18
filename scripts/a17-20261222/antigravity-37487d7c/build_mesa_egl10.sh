#!/bin/sh
set -eu
MESA=/var/tmp/gpu17-1221-fc-r5/mesa-qpr2
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa
mkdir -p "$OUT"

echo "=== 1. CHECK LIVE V08 libEGL_mesa.so VS egl-base.so ==="
V08=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/chkegl.XXXXXX)
trap 'cd /; umount "$TMP/v" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V08" "$TMP/v"
sha256sum "$TMP/v/lib64/egl/libEGL_mesa.so" /var/tmp/gpu17-1221-fc-r5/egl-base.so
ls -la "$TMP/v/lib64/egl/libEGL_mesa.so" /var/tmp/gpu17-1221-fc-r5/egl-base.so
umount "$TMP/v"

echo "=== 2. INSPECT dri2_add_config & egl_dri2.c FOR R10G10B10A2 ==="
grep -n -C 12 "R10G10B10A2\|B10G10R10A2\|EGL_NATIVE_VISUAL_ID\|rgb_masks\|color_format" "$MESA/src/egl/drivers/dri2/egl_dri2.c" | head -n 55 || true
echo "--- mesa-qpr2 platform_android.c includes ---"
sed -n '35,85p' "$MESA/src/egl/drivers/dri2/platform_android.c"

echo "=== 3. PATCH mesa-qpr2 platform_android.c (BACKUP FIRST), BUILD egl-rgb10, COMPARE, RESTORE ==="
cp "$MESA/src/egl/drivers/dri2/platform_android.c" /var/tmp/platform_android.c.orig
python3 - "$MESA/src/egl/drivers/dri2/platform_android.c" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, 'r', encoding='utf-8').read()
old = """      /* This must be after HAL_PIXEL_FORMAT_RGBA_8888, we only keep BGRA
       * visual if it turns out RGBA visual is not available.
       */
      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},
   };"""
new = """      /* This must be after HAL_PIXEL_FORMAT_RGBA_8888, we only keep BGRA
       * visual if it turns out RGBA visual is not available.
       */
      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},
      /* Keep 10-bit visuals after 8-bit so legacy apps matching only color
       * sizes still select RGBA_8888 first.
       */
      {HAL_PIXEL_FORMAT_RGBA_1010102, PIPE_FORMAT_R10G10B10A2_UNORM},
   };"""
# Handle CRLF if present
crlf = '\r\n' in txt
if crlf:
    old_c = old.replace('\n', '\r\n')
    new_c = new.replace('\n', '\r\n')
    assert txt.count(old_c) == 1, 'anchor missing (CRLF)'
    open(p, 'w', encoding='utf-8', newline='').write(txt.replace(old_c, new_c, 1))
else:
    assert txt.count(old) == 1, 'anchor missing (LF)'
    open(p, 'w', encoding='utf-8', newline='').write(txt.replace(old, new, 1))
print('PATCHED_PLATFORM_ANDROID_OK crlf=', crlf)
PY
diff -u /var/tmp/platform_android.c.orig "$MESA/src/egl/drivers/dri2/platform_android.c" > "$OUT/0002-platform-android-add-rgba1010102-visual.patch" || true
cat "$OUT/0002-platform-android-add-rgba1010102-visual.patch"

# Build inside /var/tmp/gpu17-1221-fc-r5 chroot or check how eglstep.sh runs
ls -la /var/tmp/gpu17-1221-fc-r5/compat-build/src/egl/libEGL.so 2>&1 || true
ls -la /var/tmp/gpu17-1221-fc-r5/egl-rgb10* 2>&1 || true
# Restore platform_android.c only after attempting build — first check if chroot mount is needed
grep -n 'compat-build' /var/tmp/gpu17-1221-fc-r5/build.sh /var/tmp/gpu17-1221-fc-r5/eglstep.sh 2>/dev/null || true
