#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== V4L2Encoder.cpp 150-245 (initialize / create) ==="
sed -n '150,245p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== V4L2Encoder.cpp 555-600 (configureOutputFormat) ==="
sed -n '555,600p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== V4L2Encoder.h lines 70-160 ==="
sed -n '70,160p' "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h"
echo "=== V4L2Device.cpp getSupportedEncodeProfiles / enumerate / Profile ==="
grep -n -C 8 'VIDIOC_ENUM_FRAMESIZES\|getSupportedEncode' "$V4/v4l2/V4L2Device.cpp" | head -n 30 || true
echo "=== EncodeInterface.cpp 170-255 ==="
sed -n '170,255p' "$V4/components/EncodeInterface.cpp"
echo "=== EncodeInterface.cpp 350-415 ==="
sed -n '350,415p' "$V4/components/EncodeInterface.cpp"
echo "=== EncodeComponent.cpp 410-490 (encoder creation / profile) ==="
grep -n -C 5 'getOutputProfile\|getOutputLevel\|H264\|mExtractCSD' "$V4/components/EncodeComponent.cpp" | head -n 45
echo "=== V4L2EncodeComponent.cpp ==="
sed -n '1,120p' "$V4/v4l2/V4L2EncodeComponent.cpp"
