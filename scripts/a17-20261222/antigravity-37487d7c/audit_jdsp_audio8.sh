#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. EffectImpl Volume::CTRL & setVolume ==="
grep -rn -C 5 "Volume::CTRL\|EFFECT_FLAG_VOLUME_CTRL\|setVolume" \
  "$W/hardware/interfaces/audio/aidl/default/include/effect-impl" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" 2>/dev/null | head -n 55
echo "=== 2. AudioOut_D / EffectChain POST_PROC process & volume ==="
grep -n -C 5 "EFFECT_FLAG_VOLUME_CTRL" "$W/frameworks/av/services/audioflinger/Effects.cpp" | head -n 30
echo "=== 3. Check EffectModule::configure_l for POST_PROC ==="
grep -n -C 4 "EFFECT_FLAG_TYPE_POST_PROC\|EFFECT_FLAG_DEVICE_IND" \
  "$W/frameworks/av/services/audioflinger/Effects.cpp" \
  "$W/frameworks/av/services/audioflinger/EffectChain.cpp" 2>/dev/null | head -n 40
echo "=== 4. Check StreamAlsaNonBlock 2ch->4ch mapping ==="
grep -n -C 8 "channels\|4\|tfa\|TDM\|upmix\|mirror" "$W/hardware/interfaces/audio/aidl/default/alsa/StreamAlsaNonBlock.cpp" 2>/dev/null | head -n 50 || true
echo "=== 5. Check SystemUI-joint build progress ==="
tail -n 8 /var/tmp/sysui-joint-37487d7c/build.log 2>/dev/null || true
