#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== ComponentStore.cpp encode profiles ==="
grep -n -C 8 'encoder\|HEVC\|querySupportedProfiles' "$V4/components/ComponentStore.cpp" | head -n 45
echo "=== V4L2Device.cpp getSupportedResolution / enumerateSupported ==="
grep -n -C 8 'getSupportedEncode\|getSupportedDecode\|kEncoder' "$V4/v4l2/V4L2Device.cpp" | head -n 45
echo "=== V4L2Device.cpp 1495-1535 & 1720-1765 ==="
sed -n '1495,1535p' "$V4/v4l2/V4L2Device.cpp"
echo "=== V4L2ComponentFactory.cpp 60-115 ==="
sed -n '60,115p' "$V4/v4l2/V4L2ComponentFactory.cpp"
echo "=== V4L2Device.cpp query HEVC profile/level ==="
grep -n -C 5 'V4L2_MPEG_VIDEO_HEVC_PROFILE' "$V4/v4l2/V4L2Device.cpp" | head -n 30
