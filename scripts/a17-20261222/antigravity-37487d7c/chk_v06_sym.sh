#!/bin/sh
set -eu
V5=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img
SO6=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06/libv4l2_codec2_components.so
modprobe erofs
tmp=$(mktemp -d /var/tmp/sym6.XXXXXX)
trap 'cd /; umount "$tmp/v" 2>/dev/null || true; rm -rf "$tmp"' EXIT
mkdir "$tmp/v"
mount -t erofs -o loop,ro "$V5" "$tmp/v"
nm -D --undefined-only "$tmp/v/lib64/libv4l2_codec2_components.so" | sort > "$tmp/u5"
nm -D --undefined-only "$SO6" | sort > "$tmp/u6"
echo "=== NEW UNDEFINED SYMBOLS IN V06 ==="
comm -13 "$tmp/u5" "$tmp/u6" | head -n 40
echo "=== REMOVED UNDEFINED SYMBOLS IN V06 ==="
comm -23 "$tmp/u5" "$tmp/u6" | head -n 20
nm -D --defined-only "$tmp/v/lib64/libv4l2_codec2_components.so" | sort > "$tmp/d5"
nm -D --defined-only "$SO6" | sort > "$tmp/d6"
echo "=== REMOVED DEFINED SYMBOLS IN V06 ==="
comm -23 "$tmp/d5" "$tmp/d6" | head -n 20
echo "=== CHECK DONE ==="
