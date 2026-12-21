#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check audio APEX key/cert/build & apexer ==="
grep -rn "com.android.hardware.certificate\|com.android.hardware.key" "$W/hardware/interfaces/audio" "$W/device/lenovo/tb371fc" "$W/system/apex" 2>/dev/null | head -n 20 || true
ls -la "$W/hardware/interfaces/apex" "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio" 2>/dev/null || true
find "$W/out" -maxdepth 4 -name "apexer" -o -name "deapexer" -o -name "com.android.hardware.audio.apex" 2>/dev/null | head -n 15 || true
echo "=== 2. Check existing libjamesdsp/audio_effects build method ==="
grep -rn "name: \"com.android.hardware.certificate\"\|name: \"com.android.hardware.key\"" "$W/hardware/interfaces" "$W/build" 2>/dev/null | head -n 10 || true
echo "=== 3. Check external/v4l2_codec2/components/DecodeComponent.cpp clean hash ==="
sha256sum "$W/external/v4l2_codec2/components/DecodeComponent.cpp" "$W/external/v4l2_codec2/components/DecodeInterface.cpp" "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h"
echo "=== 4. Check C2_PARAMKEY_HDR_DYNAMIC_INFO & CCodec.cpp lines 3315-3365 ==="
nl -ba "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" | sed -n '3315,3365p'
echo "=== 5. Check diff between live audio_effects_config.xml and native-stage1 ==="
diff -u /mnt/e/TB371FC-Repair-1219/live-grab-hdr-audio/audio/audio_effects_config.xml /mnt/e/TB371FC-Repair-1219/native-stage1/audio/audio_effects_config.xml | head -n 60 || true
