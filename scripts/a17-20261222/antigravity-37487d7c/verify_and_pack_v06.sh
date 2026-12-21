#!/bin/sh
set -eu
SO=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06/libv4l2_codec2_components.so
echo "=== size & sha256 ==="
ls -la "$SO"
sha256sum "$SO"
echo "=== readelf NEEDED ==="
readelf -d "$SO" | grep NEEDED
echo "=== readelf LOAD align ==="
readelf -l "$SO" | grep -A1 LOAD
echo "=== pack_v06 ==="
tr -d '\r' < <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/pack_v06.sh | sh
