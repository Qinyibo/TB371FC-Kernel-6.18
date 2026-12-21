#!/bin/sh
set -eu
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/nwchk.XXXXXX)
trap 'cd /; umount "$TMP/s" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/s"
mount -t erofs -o loop,ro,nodev,nosuid,noexec /mnt/e/TB371FC-Recovered-20261217/system_a.img "$TMP/s"
readelf --version-info "$TMP/s/system/lib64/libnativewindow.so" | grep -A 8 'Version definition' || true
nm -D --defined-only "$TMP/s/system/lib64/libnativewindow.so" | grep -E 'ANativeWindow_getFormat|AHardwareBuffer_acquire'
echo "=== STRIP DEBUG TEST ==="
cp /mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa/libEGL_mesa-rgb10-25.2.8.so "$TMP/new.so"
/var/tmp/gpu17-1221-fc-r5/tools/llvm-strip --strip-debug "$TMP/new.so" 2>/dev/null || strip --strip-debug "$TMP/new.so"
ls -la "$TMP/new.so"
