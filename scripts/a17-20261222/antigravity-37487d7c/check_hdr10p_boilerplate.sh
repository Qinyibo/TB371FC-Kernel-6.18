#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO in codec2/components ==="
grep -rn -C 6 "C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO\|C2StreamHdrDynamicMetadataInfo" "$W/frameworks/av/media/codec2/components" 2>/dev/null | head -n 55 || true
echo "=== 2. Check HDR10+ byte format in cts / libstagefright ==="
grep -rn -C 5 "0xb5.*0x00.*0x3c\|2094.*40\|0x003c" "$W/frameworks/av/media/codec2" "$W/frameworks/av/media/libstagefright" 2>/dev/null | head -n 45 || true
echo "=== 3. Check NALBitReader emulation prevention ==="
grep -rn -C 8 "class NALBitReader\|NALBitReader::" "$W/external/v4l2_codec2/common" 2>/dev/null | head -n 45 || true
echo "=== 4. Check DecodeComponent.cpp onOutputFrame / onWorkDone ==="
grep -n -C 8 "mWorksAtDecoder" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 45 || true
