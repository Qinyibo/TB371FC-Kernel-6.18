#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== DecodeComponent.cpp 445-565 ==="
nl -ba "$V/components/DecodeComponent.cpp" | sed -n '445,565p'
echo "=== DecodeComponent.cpp 825-865 ==="
nl -ba "$V/components/DecodeComponent.cpp" | sed -n '825,865p'
echo "=== DecodeComponent.cpp 350-415 (start/stop/reset) ==="
grep -n -A 15 "stopTask\|resetTask\|releaseTask\|void DecodeComponent::flushTask" "$V/components/DecodeComponent.cpp"
echo "=== V4L2Decoder.cpp 360-440 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '360,440p'
echo "=== V4L2Decoder.h ==="
cat "$V/v4l2/include/v4l2_codec2/v4l2/V4L2Decoder.h"
echo "=== Android.bp in v4l2_codec2 ==="
cat "$V/v4l2/Android.bp" "$V/components/Android.bp" 2>/dev/null
