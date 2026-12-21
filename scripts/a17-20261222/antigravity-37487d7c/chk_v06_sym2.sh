#!/bin/sh
set -eu
V5=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img
SO6=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06/libv4l2_codec2_components.so
modprobe erofs
tmp=$(mktemp -d /var/tmp/sym6b.XXXXXX)
trap 'cd /; umount "$tmp/v" 2>/dev/null || true; rm -rf "$tmp"' EXIT
mkdir "$tmp/v"
mount -t erofs -o loop,ro "$V5" "$tmp/v"
nm -D --defined-only "$tmp/v/lib64/libv4l2_codec2_components.so" | awk '{print $NF}' | sort -u > "$tmp/d5"
nm -D --defined-only "$SO6" | awk '{print $NF}' | sort -u > "$tmp/d6"
echo "=== REMOVED DEFINED SYM NAMES ==="
comm -23 "$tmp/d5" "$tmp/d6" | head -n 30
echo "=== ADDED DEFINED SYM NAMES ==="
comm -13 "$tmp/d5" "$tmp/d6" | head -n 30
echo "=== CHECK C2HdrDynamicMetadataStruct in live vendor libs ==="
readelf -d "$SO6" | grep NEEDED | head -n 5
echo "=== CHECK libcodec2_vndk.so in V05 ==="
nm -D --defined-only "$tmp/v/lib64/libcodec2_vndk.so" 2>/dev/null | grep -E 'C2HdrDynamicMetadataStruct|C2ParamFieldValuesBuilderIh' || echo "NOT_IN_VENDOR_LIBCODEC2_VNDK"
ls -la "$tmp/v/lib64/libcodec2"* 2>/dev/null || true
