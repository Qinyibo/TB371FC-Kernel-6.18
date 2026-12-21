#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== V4L2Decoder.cpp 441-625 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '441,625p'
echo "=== Check V4L2Decoder::startOutputQueue / 200-260 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '200,260p'
echo "=== Check out/soong/build.tb371fc.ninja has libjamesdspaidl ==="
grep -m 3 "libjamesdspaidl.so" /var/tmp/role47-01a293b9/ubuntu/work/out/soong/build.tb371fc.ninja || echo "NOT_FOUND"
