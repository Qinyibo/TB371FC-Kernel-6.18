#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== grep CODEC_CONFIG / CSD / csd in v4l2_codec2 ==="
grep -rn -C 4 "CODEC_CONFIG\|csd\|CodecConfig\|codec_config" "$V/components/" "$V/v4l2/" | head -n 90
echo "=== V4L2DecodeComponent.cpp queue/flush ==="
grep -n -C 5 "FLAG_CODEC_CONFIG\|mDecoder->decode\|mDecoder->flush" "$V/components/DecodeComponent.cpp" "$V/v4l2/V4L2DecodeComponent.cpp" 2>/dev/null | head -n 60
