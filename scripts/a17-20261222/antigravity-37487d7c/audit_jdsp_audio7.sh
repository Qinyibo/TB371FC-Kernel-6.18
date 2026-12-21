#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. EffectChain.cpp process_l & start_l ==="
grep -n -C 8 "start_l\|process_l\|POST_PROC" "$W/frameworks/av/services/audioflinger/EffectChain.cpp" 2>/dev/null | head -n 60 || true
echo "=== 2. Effects.cpp:1070-1125 ==="
sed -n '1070,1125p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 3. EffectModule::configure_l & process_l ==="
grep -n -C 6 "isProcessEnabled\|isProcessImplemented\|mDescriptor.flags" "$W/frameworks/av/services/audioflinger/Effects.cpp" | head -n 50
echo "=== 4. StreamAlsaNonBlock.cpp 120-350 ==="
sed -n '120,350p' "$W/hardware/interfaces/audio/aidl/default/alsa/StreamAlsaNonBlock.cpp"
echo "=== 5. TB371FC audio README.md ==="
cat "$W/device/lenovo/tb371fc/audio/README.md"
echo "=== 6. EffectsConfig.cpp stringToStreamType for DeviceEffects ==="
grep -n -C 8 "stringToStreamType\|device_type\|audio_device_from_string\|AUDIO_DEVICE" "$W/frameworks/av/media/libeffects/config/src/EffectsConfig.cpp" | head -n 45
