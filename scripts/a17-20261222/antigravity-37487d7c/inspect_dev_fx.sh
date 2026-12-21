#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== EffectsConfig.cpp ==="
grep -n -C 5 "audio_effects" "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp" | head -n 45
echo "=== EffectsConfig.cpp deviceEffects ==="
grep -n -C 15 "deviceEffects\|parseDevice\|loadDevice" "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp" | head -n 55
echo "=== AudioPolicyEffects.cpp 880-965 ==="
nl -ba "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | sed -n '880,965p'
echo "=== AudioPolicyEffects.cpp where initDefaultDeviceEffects called ==="
grep -rn "initDefaultDeviceEffects\|loadAudioEffectConfig" "$W/frameworks/av/services/audiopolicy/" | head -n 30
echo "=== vendor/etc/audio_effects_config.xml parser check ==="
grep -rn "audio_effects_config\.xml" "$W/frameworks/av/" "$W/hardware/interfaces/audio/" | head -n 25
