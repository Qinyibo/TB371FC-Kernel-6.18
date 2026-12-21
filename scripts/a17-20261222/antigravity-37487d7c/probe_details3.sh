#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Search kEffectLibPath ==="
grep -rn -C 5 "kEffectLibPath" "$W/hardware/interfaces/audio/aidl/default" || true
echo "=== 2. Search smpte2094_40 / HDR10_PLUS in frameworks/native ==="
grep -rn -iE "smpte2094_40|2094_40|2094-40|HDR10_PLUS" "$W/frameworks/native/services/surfaceflinger" "$W/frameworks/native/libs/renderengine" "$W/frameworks/native/libs/tonemap" "$W/frameworks/native/libs/ui" 2>/dev/null | head -n 60 || true
echo "=== 3. Check external/minigbm/msm.c around P010 & UBWC ==="
nl -ba "$W/external/minigbm/msm.c" | sed -n '250,330p'
echo "=== 4. Check external/v4l2_codec2 DecodeComponent.cpp output buffer / color aspects ==="
grep -n -C 8 -iE "colorAspects|HdrStatic|PROFILE_HEVC_MAIN_10|Enqueue|OnOutputBuffer" "$W/external/v4l2_codec2/components/DecodeInterface.cpp" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 80 || true
echo "=== 5. Check vendor/etc/ld.config.txt or apex soundfx linker namespace ==="
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/manifest.json" 2>/dev/null || true
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/file_contexts" 2>/dev/null || true
