#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/effect_cfg_rootcause.txt
{
echo "=== EffectConfig.cpp deviceEffects / spatializer ==="
grep -rn -C 10 -E 'deviceEffects|kUuidNameTypeMap|spatializer' "$W/hardware/interfaces/audio/aidl/default/" "$W/frameworks/av/media/libeffects/" 2>/dev/null | head -n 90
echo "=== EffectConfig.cpp ==="
find "$W/hardware/interfaces/audio/aidl/default" -name '*EffectConfig*'
echo "=== AudioPolicy/AudioFlinger deviceEffects / Spatializer ==="
grep -rn -C 6 'deviceEffect\|DeviceEffect' "$W/frameworks/av/services/audiopolicy/" "$W/frameworks/av/media/audioaidlconversion/" "$W/hardware/interfaces/audio/aidl/default/" 2>/dev/null | head -n 70
echo "=== SpatializerHelper effectExpected ==="
grep -rn -C 10 'effectExpected' "$W/frameworks/base/services/core/java/com/android/server/audio/" 2>/dev/null | head -n 40
echo "=== SpatializerSw kDesc / UUID ==="
cat "$W/hardware/interfaces/audio/aidl/default/spatializer/SpatializerSw.h"
echo "=== audio_effects_config.xml in tb371fc ==="
grep -rn 'audio_effects\|spatializer' "$W/device/lenovo/tb371fc/" 2>/dev/null || true
echo "=== DONE_RC ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
