#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== Spatializer no supportted ==="
  grep -rn "Spatializer no supportted\|No Spatializer found\|mSpatializer" "$W/frameworks/av/services/audiopolicy" "$W/frameworks/base/services/core/java/com/android/server/audio" 2>/dev/null | head -n 50 || true

  echo "=== audio_effects_config / EffectsConfig / AudioPolicyEffects ==="
  grep -rn "audio_effects_config\|audio_effects\.xml\|EFFECT_CONFIG_FILE" "$W/frameworks/av/services" "$W/frameworks/av/media/libeffects" "$W/system/media/audio_effects" "$W/hardware/interfaces/audio" 2>/dev/null | head -n 60 || true

  echo "=== AudioPolicyEffects::addDeviceEffect / EffectConfig ==="
  grep -rn -n -C 5 "getDeviceEffects\|deviceEffects\|mDeviceEffects" "$W/frameworks/av/services/audiopolicy" "$W/frameworks/av/services/audioflinger" "$W/frameworks/av/media/libeffects" "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" 2>/dev/null | head -n 80 || true

  echo "=== AudioFlinger EffectConfig / Spatializer init ==="
  sed -n '1,120p' "$W/frameworks/av/services/audiopolicy/service/Spatializer.cpp" 2>/dev/null || true

  echo "=== SpatializerPolicyCallback / Spatializer::supportsHeadTracking / create ==="
  grep -rn -n "Spatializer::create\|isSpatializerSupported\|EFFECT_TYPE_SPATIALIZER" "$W/frameworks/av/services/audiopolicy" 2>/dev/null | head -n 40 || true

  echo "=== audio_effects_config.xml examples in AOSP ==="
  find "$W/hardware/interfaces/audio" -name '*effects*.xml' 2>/dev/null || true
} > "$S/audio_rootcause_trace.txt" 2>&1
echo "OK"
