#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== V4L2Decoder.cpp 318-420 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '318,420p'
echo "=== HEVCNalParser::locateIDR ==="
grep -n -A 25 "locateIDR" "$V/common/HEVCNalParser.cpp"
echo "=== Check V4L2Decoder.cpp:455..510 + mPendingDRC refs ==="
grep -n -C 3 "mPendingDRC" "$V/v4l2/V4L2Decoder.cpp" "$V/v4l2/V4L2Decoder.h"
echo "=== Check V16 build status ==="
ps -o pid,stat,time,comm | grep -E "soong|siso|ninja|clang" || true
tail -n 6 /var/tmp/v16-jdsp-37487d7c/build.log
