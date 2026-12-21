#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== V4L2ComponentStore.cpp ==="
cat "$V4/v4l2/V4L2ComponentStore.cpp"
echo "=== EncodeInterface.cpp lines 250-340 ==="
sed -n '250,340p' "$V4/components/EncodeInterface.cpp"
echo "=== EncodeInterface.h lines 40-100 ==="
sed -n '40,100p' "$V4/components/include/v4l2_codec2/components/EncodeInterface.h"
echo "=== V4L2Encoder.cpp lines 590-695 ==="
sed -n '590,695p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== V4L2Encoder.cpp c2Profile / level / extract ==="
grep -n -C 3 'H264\|VP8\|VP9\|HEVC\|SPS\|VPS\|PPS\|keyFrame' "$V4/components/EncodeComponent.cpp" | head -n 55
echo "=== V4L2ComponentFactory.cpp ==="
grep -n -C 3 'isEncoder\|kH264\|kVP\|kHEVC' "$V4/v4l2/V4L2ComponentFactory.cpp"
