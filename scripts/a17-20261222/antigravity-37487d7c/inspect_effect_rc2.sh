#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/effect_cfg_rootcause2.txt
{
echo "=== mHasSpatializerEffect in AudioService.java ==="
grep -rn -C 8 'mHasSpatializerEffect' "$W/frameworks/base/services/core/java/com/android/server/audio/" | head -n 55
echo "=== Spatializer no supportted ==="
grep -rn -C 12 'no supportted' "$W/frameworks/av/services/audiopolicy/" | head -n 45
echo "=== AudioPolicyEffects loadAudioEffectConfig ==="
grep -n -C 12 'queryProcessing\|loadAudioEffectConfig\|audio_effects\.xml' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | head -n 75
echo "=== EffectConfig.cpp deviceEffects / kUuidNameTypeMap ==="
grep -n -C 12 -E 'deviceEffects|kUuidNameTypeMap|parseProcessing|getProcessingMap' "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" | head -n 95
echo "=== AudioEffect.queryEffects android.jar / d8 check ==="
ls -l "$W/prebuilts/sdk/tools/linux/bin/d8" "$W/prebuilts/sdk/36/public/android.jar" "$W/prebuilts/sdk/35/public/android.jar" "$W/prebuilts/sdk/34/public/android.jar" 2>/dev/null || true
ls "$W/prebuilts/sdk/" 2>/dev/null | head -n 25 || true
echo "=== DONE_RC2 ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
