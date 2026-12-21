#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. DecodeComponent.cpp lines 45-160 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '45,160p'
echo "=== 2. DecodeComponent.cpp lines 440-700 (grep hdr/output) ==="
grep -n -C 12 -E "readHdrSei|mHdrStatic|onOutputFrameReady|reportWork|sendInput|decode(" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 100 || true
echo "=== 3. ExtensionEffect.cpp & .h ==="
cat "$W/hardware/interfaces/audio/aidl/default/extension/ExtensionEffect.h" 2>/dev/null || ls -la "$W/hardware/interfaces/audio/aidl/default/extension/"
cat "$W/hardware/interfaces/audio/aidl/default/extension/ExtensionEffect.cpp" 2>/dev/null | head -n 80 || true
echo "=== 4. EffectConfig.cpp lines 175-225 ==="
nl -ba "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" | sed -n '175,225p'
echo "=== 5. Check C2_PARAMKEY_HDR_DYNAMIC_METADATA in frameworks/av ==="
grep -rn "C2StreamHdrDynamicMetadataInfo\|C2_PARAMKEY_HDR_DYNAMIC_METADATA" "$W/frameworks/av/media/codec2" 2>/dev/null | head -n 25 || true
echo "=== 6. Check C2Config::PROFILE_HEVC_MAIN_10_HDR10_PLUS ==="
grep -rn "PROFILE_HEVC_MAIN_10_HDR10_PLUS" "$W/frameworks/av/media/codec2" "$W/external/v4l2_codec2" 2>/dev/null | head -n 20 || true
