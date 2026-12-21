#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. hardware/interfaces/audio/aidl/default/EffectConfig.cpp deviceEffects ==="
grep -n -C 15 "deviceEffects" "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" 2>/dev/null || true
echo "=== 2. AudioFlinger EffectChain::process_l / Threads.cpp createEffect_l for POST_PROC ==="
grep -n -C 6 "EFFECT_FLAG_TYPE_POST_PROC\|isProcessImplemented\|mEffects\[i\]->process" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" \
  "$W/frameworks/av/services/audioflinger/Threads.cpp" 2>/dev/null | head -n 60
echo "=== 3. Check EffectModule::configure_l / start_l / isOffloadable / isProcess ==="
grep -n -C 6 "EFFECT_FLAG_TYPE_PRE_PROC\|EFFECT_FLAG_TYPE_POST_PROC" \
  "$W/frameworks/av/services/audioflinger/EffectChain.cpp" 2>/dev/null || true
sed -n '1800,1850p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 4. Check Effects.cpp EffectModule::process ==="
grep -n -C 12 "void EffectModule::process(" "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 5. Check Effects.cpp EffectModule::isEffectType / start_internal ==="
grep -n -C 6 "addEffectToHal_l" "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 6. Check AudioPolicyEffects.cpp loadAudioEffectConfig ==="
sed -n '900,965p' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp"
echo "=== 7. Check TB371FC audio HAL source (4ch upmix / ALSA) ==="
grep -rn "TB371FC\|period_size\|1440\|4096" "$W/hardware/interfaces/audio/aidl/default" "$W/device/lenovo/tb371fc/audio" 2>/dev/null | head -n 40
