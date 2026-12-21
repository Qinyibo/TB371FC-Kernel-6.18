#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== V4L2Decoder.cpp search Selected driver default / Need / changeResolution / flush / P010 ==="
grep -n -C 12 "Selected driver default\|Need .* output buffers\|P010\|SOURCE_CHANGE\|128" "$V/v4l2/V4L2Decoder.cpp" | head -n 140
echo "=== V4L2Decoder.cpp flush / start / changeResolution ==="
grep -n -C 15 "void V4L2Decoder::flush\|void V4L2Decoder::changeResolution\|Set state" "$V/v4l2/V4L2Decoder.cpp" | head -n 100
