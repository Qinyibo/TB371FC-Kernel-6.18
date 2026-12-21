#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== EncodeHelpers.h ==="
cat "$V4/common/include/v4l2_codec2/common/EncodeHelpers.h"
echo "=== HEVCNalParser.h constants ==="
grep -n 'kVPS\|kSPS\|kPPS\|kIDR\|type()' "$V4/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "=== V4L2Device.cpp c2ProfileToV4L2H264Profile ==="
grep -n -A 25 'c2ProfileToV4L2H264Profile\|c2LevelToV4L2' "$V4/v4l2/V4L2Device.cpp" | head -n 35
echo "=== V4L2Encoder.cpp lines 685-708 ==="
sed -n '685,708p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== EncodeInterface.cpp lines 135-175 & 275-295 ==="
sed -n '135,175p' "$V4/components/EncodeInterface.cpp"
echo "---"
sed -n '275,295p' "$V4/components/EncodeInterface.cpp"
echo "=== EncodeComponent.cpp lines 600-660 (configure / inject / csd) ==="
grep -n -C 5 'prependSPSPPSToIDR\|extractCSDInfo\|isH264\|PROFILE_AVC' "$V4/components/EncodeComponent.cpp" "$V4/v4l2/V4L2Encoder.cpp" | head -n 55
echo "=== Check V06b libv4l2_codec2_components.so patch ==="
grep -n '^\+\+\+ ' /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10pb/hdr10p-v4l2-codec2.patch 2>/dev/null || true
