#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== Effects.cpp 3600-3690 ==="
sed -n '3600,3690p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== DeviceEffectManager.cpp 170-210 ==="
sed -n '170,210p' "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp"
echo "=== Check EffectChain::process / addEffectToHal in AIDL audio HAL ==="
grep -rn "addEffect\|removeEffect" "$W/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 30
echo "=== Check EffectsConfig.cpp 240-290 ==="
sed -n '240,290p' "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp"
echo "=== Check audio_effects_config.xml examples with deviceEffects in AOSP ==="
grep -rn -C 5 "deviceEffects" "$W/hardware/interfaces/audio/aidl/default/audio_effects_config.xml" 2>/dev/null | head -n 30
