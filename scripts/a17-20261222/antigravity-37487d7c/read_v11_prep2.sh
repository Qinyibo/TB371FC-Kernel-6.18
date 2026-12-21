#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== V4L2Encoder.cpp 940-995 ==="
sed -n '940,995p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== V4L2Encoder.cpp header files & Android.bp ==="
cat "$V4/v4l2/Android.bp"
echo "=== common/Android.bp ==="
cat "$V4/common/Android.bp"
echo "=== HEVC constants in EncodeHelpers / H264.h / HEVCNalParser.cpp ==="
grep -n 'k.*Type' "$V4/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "=== V4L2Device.cpp getSupportedEncodeProfiles ==="
grep -n -A 25 'getSupportedEncodeProfiles' "$V4/v4l2/V4L2Device.cpp" | head -n 30
echo "=== Check patch_v06.py status in /work/external/v4l2_codec2 ==="
grep -n 'Main10HDR10Plus\|ST2094' "$V4/components/DecodeComponent.cpp" "$V4/components/DecodeInterface.cpp" 2>/dev/null | head -n 10 || echo "V4L2_TREE_CLEAN_NO_HDR10P"
