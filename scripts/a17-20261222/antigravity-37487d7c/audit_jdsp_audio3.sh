#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. DeviceEffectManager.cpp ==="
grep -n -C 2 "POST_PROC\|INSERT\|HW_ACC\|createEffect\|addEffect\|setDevice\|mEffects\|EffectChain" \
  "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp" | head -n 90
echo "=== 2. DeviceEffectManager::checkEffect / EffectModule::configure ==="
grep -n -C 4 "EFFECT_FLAG_TYPE_POST_PROC" \
  "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" \
  "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" 2>/dev/null | head -n 80
echo "=== 3. Effects.cpp:3595-3670 (DeviceEffectProxy::setDevice / addEffect) ==="
sed -n '3595,3675p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 4. tfa98xx & q6/pcm formats in ACK ==="
grep -rn "SNDRV_PCM_FMTBIT" /root/ack61865/sound/soc/codecs/tfa989x.c /root/ack61865/sound/soc/qcom/qdsp6/ 2>/dev/null | head -n 40
echo "=== 5. Check EffectsConfig.cpp parseDeviceEffects ==="
sed -n '250,287p' "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp"
echo "=== 6. Check AudioPolicyEffects.cpp deviceEffects parser ==="
grep -n -C 8 "deviceprocess" "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | head -n 50
echo "=== 7. Check vendor Audio HAL StreamAlsa / ModulePrimary for TB371FC ==="
grep -rn "TB371FC\|CARD_0_DEV_0\|period_size\|frame_count\|PCM_FORMAT" \
  "$W/device/lenovo/tb371fc/audio" \
  "$W/hardware/interfaces/audio/aidl/default/alsa" 2>/dev/null | head -n 40
echo "=== 8. Check jamesdsp/EffectImpl.cpp process / setParameter / flags ==="
grep -n -C 4 "Flags::Type::POST_PROC\|kDesc\|effectProcessImpl\|commandImpl" \
  "$W/hardware/interfaces/audio/aidl/default/include/core-impl" \
  "$W/hardware/interfaces/audio/aidl/default/include/effect-impl" 2>/dev/null | head -n 30
grep -rn "Flags::Type::POST_PROC" "$W/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 20
echo "=== 9. Check existing pack_s04_shade47.sh / role47 lock ==="
cat /var/tmp/sysui-joint-37487d7c/build.log 2>/dev/null | tail -n 12 || true
