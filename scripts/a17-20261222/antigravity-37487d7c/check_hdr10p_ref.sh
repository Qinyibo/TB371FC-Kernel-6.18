#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. C2SoftHevcDec.cpp HDR10+ / dynamic metadata reference ==="
grep -rn -C 8 -E "HDR10|HdrDynamic|2094|type_ ==|hdr10_plus" "$W/frameworks/av/media/codec2/components/hevc" 2>/dev/null | head -n 70 || true
echo "=== 2. DecodeComponent.cpp remaining readHdrSei/mHdrStatic lines ==="
grep -n -C 15 -E "readHdrSei|mHdrStatic" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | tail -n 100
echo "=== 3. PROFILE_HEVC_MAIN_10 in external/v4l2_codec2 ==="
grep -rn -C 5 "PROFILE_HEVC_MAIN_10\|PROFILE_HEVC_MAIN" "$W/external/v4l2_codec2" || true
echo "=== 4. Codec2InfoBuilder.cpp Main10HDRPlus mapping ==="
grep -rn -C 8 "PROFILE_HEVC_MAIN_10_HDR10_PLUS\|MAIN_10_HDR10_PLUS\|HDR10_PLUS\|HDR_DYNAMIC" "$W/frameworks/av/media/codec2/sfplugin" 2>/dev/null | head -n 60 || true
echo "=== 5. Check C2Config.h C2StreamHdrDynamicMetadataInfo lines 2100-2140 ==="
nl -ba "$W/frameworks/av/media/codec2/core/include/C2Config.h" | sed -n '2100,2145p'
echo "=== 6. Check Codec2InfoBuilder.cpp line 130-165 ==="
nl -ba "$W/frameworks/av/media/codec2/sfplugin/Codec2InfoBuilder.cpp" | sed -n '130,165p'
