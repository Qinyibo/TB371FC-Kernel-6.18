#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== 1. V4L2ComponentCommon.h/.cpp ==="
cat "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2ComponentCommon.h"
echo "--- .cpp ---"
cat "$V4/v4l2/V4L2ComponentCommon.cpp"
echo "=== 2. V4L2ComponentStore.cpp ==="
cat "$V4/v4l2/V4L2ComponentStore.cpp"
echo "=== 3. V4L2Encoder.cpp configure / H264 / profile / level ==="
sed -n '570,670p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== 4. V4L2Device.cpp c2ProfileToV4L2PixFmt & HEVC ==="
grep -n -C 5 'PROFILE_HEVC\|V4L2_PIX_FMT_HEVC' "$V4/v4l2/V4L2Device.cpp" | head -n 45
echo "=== 5. EncodeInterface.cpp codecs ==="
grep -n -C 4 'VideoCodec::\|H264\|VP8\|VP9\|HEVC' "$V4/components/EncodeInterface.cpp" | head -n 55
echo "=== 6. CHECK crabbyavif bindgen in build.tb371fc.ninja ==="
grep -n -m 3 'libyuv_bindgen\.rs' "$W/out/soong/build.tb371fc.ninja" | cut -c1-200 || true
