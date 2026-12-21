#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== 1. EncodeHelpers.cpp 100-260 ==="
sed -n '100,260p' "$V4/common/EncodeHelpers.cpp"
echo "=== 2. HEVCNalParser.h ==="
cat "$V4/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "=== 3. V4L2Encoder.h ==="
cat "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h"
echo "=== 4. V4L2Device.h profile/level helpers ==="
grep -n 'Profile\|Level\|c2Profile\|v4l2' "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2Device.h" | head -n 30
echo "=== 5. V4L2Encoder.cpp 1-60 & 590-655 ==="
sed -n '1,30p' "$V4/v4l2/V4L2Encoder.cpp"
echo "---"
sed -n '590,625p' "$V4/v4l2/V4L2Encoder.cpp"
