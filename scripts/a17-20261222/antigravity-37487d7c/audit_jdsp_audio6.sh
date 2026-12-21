#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. EffectsConfig.cpp stringToStreamType (175-245) ==="
sed -n '175,245p' "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp"
echo "=== 2. Stream.cpp addEffect / removeEffect ==="
sed -n '1005,1035p' "$W/hardware/interfaces/audio/aidl/default/Stream.cpp"
echo "=== 3. Effects.cpp:1040-1080 ==="
sed -n '1040,1080p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 4. EffectChain::addEffect_l / process_l POST_PROC ==="
grep -n -C 5 "EFFECT_FLAG_TYPE\|POST_PROC\|isProcessEnabled\|AUDIO_SESSION_DEVICE" "$W/frameworks/av/services/audioflinger/EffectChain.cpp" 2>/dev/null | head -n 50
echo "=== 5. Check StreamAlsaNonBlock.cpp 4ch / format ==="
cat "$W/hardware/interfaces/audio/aidl/default/alsa/StreamAlsaNonBlock.cpp" | head -n 120
echo "=== 6. Check AudioPolicyEffects.cpp loadDeviceProcessingChain ==="
grep -n -C 15 "loadDeviceProcessingChain" "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | head -n 50
echo "=== 7. Check EffectFactoryHalAidl / EffectConfig.cpp device usage ==="
grep -rn "Processing::Type::device\|getProcessingMap" "$W/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 30
echo "=== 8. Check tfa98xx driver source location in WSL ==="
find /root/ack61865 /root/ack-10a.KE7rGK -maxdepth 4 -iname "*tfa*" 2>/dev/null | head -n 20
ls -la /var/tmp/role47-01a293b9/ubuntu/work/device/lenovo/tb371fc/audio/
