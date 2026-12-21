#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Effects.cpp POST_PROC checks ==="
sed -n '1038,1065p;1152,1180p;3570,3595p' "$W/frameworks/av/services/audioflinger/Effects.cpp"
echo "=== 2. DeviceEffectManager.cpp create/check ==="
sed -n '1,140p' "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp"
echo "=== 3. AudioPolicyEffects.cpp mDeviceEffects ==="
sed -n '925,975p' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp"
echo "=== 4. primary_audio_policy_configuration.xml ==="
cat "$W/device/lenovo/tb371fc/audio/primary_audio_policy_configuration.xml"
echo "=== 5. StreamAlsa / audio HAL PCM format ==="
grep -rn "pcm_format\|PCM_FORMAT_S\|AUDIO_FORMAT_PCM_" \
  "$W/hardware/interfaces/audio/aidl/default/alsa" \
  "$W/hardware/interfaces/audio/aidl/default/primary" \
  "$W/device/lenovo/tb371fc/audio" 2>/dev/null | head -n 40
echo "=== 6. tfa98xx driver ==="
find /mnt/e/TB371FC-Repair-1219 /root/ack61865 /root/ack-net.A9YKhA -maxdepth 6 -iname "*tfa98*" 2>/dev/null | head -n 30
grep -rn "SNDRV_PCM_FMTBIT\|tfa98.*dai\|tfa98.*rates\|tfa98.*formats" \
  /root/ack-net.A9YKhA/build/src /root/ack61865/sound/soc/codecs 2>/dev/null | head -n 40
