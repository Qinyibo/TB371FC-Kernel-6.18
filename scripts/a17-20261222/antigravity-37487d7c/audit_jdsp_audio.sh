#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
K=/root/ack61865
echo "=== 1. DeviceEffectManager / EffectChain POST_PROC / INSERT checks ==="
grep -rn "DEVICE_EFFECT\|createDeviceEffect\|isDeviceEffect\|POST_PROC\|INSERT\|Flags::Type" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" \
  "$W/frameworks/av/media/libeffects/config" \
  "$W/frameworks/av/services/audiopolicy" 2>/dev/null | head -n 60

echo "=== 2. DeviceEffectManager.cpp / EffectsConfig.cpp ==="
ls -la "$W/frameworks/av/services/audiopolicy/service/" "$W/frameworks/av/services/audioflinger/" 2>/dev/null | head -n 60
grep -rn "TYPE_INSERT\|POST_PROC\|EFFECT_FLAG_TYPE" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" \
  "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" \
  "$W/frameworks/av/services/audiopolicy/common/managerdefinitions/src/EffectDescriptor.cpp" 2>/dev/null | head -n 40
grep -rn -C 4 "deviceEffects\|addDeviceEffect\|EFFECT_FLAG_TYPE" \
  "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" 2>/dev/null | head -n 60
grep -rn -C 5 "EFFECT_FLAG_TYPE_POST_PROC\|Flags::Type::POST_PROC\|DEVICE" \
  "$W/frameworks/av/services/audioflinger/EffectConfiguration.cpp" \
  "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" 2>/dev/null | head -n 80

echo "=== 3. audio_effects_config & apex files in device/lenovo/tb371fc ==="
find "$W/device/lenovo/tb371fc" -maxdepth 4 \( -name "*audio*" -o -name "*james*" -o -name "*apex*" -o -name "*effect*" \) 2>/dev/null | head -n 60

echo "=== 4. StreamAlsa / ALSA PCM formats in vendor audio HAL ==="
grep -rn "StreamAlsa\|PCM_FORMAT_\|SNDRV_PCM_FORMAT\|bit_width\|format_" \
  "$W/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 50

echo "=== 5. tfa98xx driver formats in ACK 6.18.65 & vendor modules ==="
find "$K" /root -maxdepth 5 -iname "*tfa98*" 2>/dev/null | head -n 30
grep -rn "SNDRV_PCM_FMTBIT\|tfa98xx_pcm_formats\|RATES\|FORMATS" \
  "$K/sound/soc/codecs/"*tfa* 2>/dev/null | head -n 40

echo "=== 6. Check AudioEffect XML schema for deviceEffects ==="
grep -rn -C 8 "deviceEffects" \
  "$W/hardware/interfaces/audio/aidl/default/config" \
  "$W/frameworks/av/media/libeffects/config" 2>/dev/null | head -n 60
