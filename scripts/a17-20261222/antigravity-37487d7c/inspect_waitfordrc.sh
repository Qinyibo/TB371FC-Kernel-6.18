#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== V4L2Decoder.cpp 1-115 (waitForDRC) ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '1,115p'
echo "=== V4L2Decoder.cpp 318-420 (pumpDecodeRequest) ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '318,420p'
echo "=== HEVCNalParser / NalParser ==="
grep -rn "waitForDRC\|HEVC" "$V/v4l2/" "$V/common/HEVCNalParser.cpp" | head -n 40
