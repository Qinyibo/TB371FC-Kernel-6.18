#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. DecodeComponent.cpp usages of readHdrSei / mHdrStatic / onOutputFrameReady ==="
grep -n -C 12 -E "readHdrSei|mHdrStatic|onOutputFrameReady|reportWork|sendInput|decode\(" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '1,130p'
echo "=== 2. DecodeComponent.cpp lines 600-850 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '600,820p' | grep -n -C 6 -E "mHdr|output|buffer|configUpdate|ordinal|timestamp" | head -n 90 || true
echo "=== 3. C2Config.h C2StreamHdrDynamicMetadataInfo & HEVC HDR10+ profile ==="
nl -ba "$W/frameworks/av/media/codec2/core/include/C2Config.h" | sed -n '2085,2138p'
grep -n "PROFILE_HEVC" "$W/frameworks/av/media/codec2/core/include/C2Config.h" | head -n 30 || true
echo "=== 4. Codec2InfoBuilder.cpp lines 135-170 ==="
nl -ba "$W/frameworks/av/media/codec2/sfplugin/Codec2InfoBuilder.cpp" | sed -n '135,170p'
echo "=== 5. Check CCodec.cpp line 3270-3385 ==="
nl -ba "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" | sed -n '3270,3315p'
echo "=== 6. Check DecodeInterface.cpp mHdrStaticMetadata ==="
grep -n -C 8 -E "HdrStatic|hdr" "$W/external/v4l2_codec2/components/DecodeInterface.cpp" | head -n 60 || true
