#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
L=/var/tmp/role47-01a293b9/ubuntu
DP3=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/DisplayProbe3.apk
cp "$DP3" "$L/tmp/dp3.apk"
chroot "$L" /bin/bash -c '
export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
/work/out/host/linux-x86/bin/aapt2 dump badging /tmp/dp3.apk | head -n 12
'
rm -f "$L/tmp/dp3.apk"
echo "=== CHECK V4L2_CODEC2 ENCODER HEVC HELPERS ==="
ls -la "$W/external/v4l2_codec2/common/"
grep -n 'extractCSDInfo' "$W/external/v4l2_codec2/components/EncodeComponent.cpp" "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/EncodeComponent.h"
sed -n '120,210p' "$W/external/v4l2_codec2/components/EncodeComponent.cpp"
echo "--- check s03 proof dir ---"
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/install-01/ | tail -n 12
