#!/bin/sh
set -eu
V08=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
NEW=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa/libEGL_mesa-rgb10-25.2.8.so
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/eglcmp.XXXXXX)
trap 'cd /; umount "$TMP/v" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V08" "$TMP/v"
OLD="$TMP/v/lib64/egl/libEGL_mesa.so"
echo "=== LIVE V08 libEGL_mesa.so VS BUILT libEGL_mesa-rgb10-25.2.8.so ==="
readelf -d "$OLD" | grep NEEDED | awk '{print $5}' | sort > "$TMP/on"
readelf -d "$NEW" | grep NEEDED | awk '{print $5}' | sort > "$TMP/nn"
diff -u "$TMP/on" "$TMP/nn" && echo "NEEDED_IDENTICAL" || true
nm -D --defined-only "$OLD" | awk '{print $NF}' | sort -u > "$TMP/oe"
nm -D --defined-only "$NEW" | awk '{print $NF}' | sort -u > "$TMP/ne"
echo "OLD_EXP=$(wc -l < "$TMP/oe") NEW_EXP=$(wc -l < "$TMP/ne")"
diff -u "$TMP/oe" "$TMP/ne" && echo "EXPORTS_IDENTICAL" || true
nm -D --undefined-only "$OLD" | awk '{print $NF}' | sort -u > "$TMP/ou"
nm -D --undefined-only "$NEW" | awk '{print $NF}' | sort -u > "$TMP/nu"
echo "OLD_UND=$(wc -l < "$TMP/ou") NEW_UND=$(wc -l < "$TMP/nu")"
echo "ONLY_IN_NEW_UND:"
comm -13 "$TMP/ou" "$TMP/nu" | head -n 30
echo "ONLY_IN_OLD_UND:"
comm -23 "$TMP/ou" "$TMP/nu" | head -n 30
echo "=== CHECK IF LIVE V08 libEGL_mesa.so IS UNSTRIPPED OR DIFFERENT VERSION ==="
file "$OLD" "$NEW" 2>/dev/null || true
strings "$OLD" | grep -E 'Mesa [0-9]+\.[0-9]+' | head -n 5 || true
strings "$NEW" | grep -E 'Mesa [0-9]+\.[0-9]+' | head -n 5 || true
