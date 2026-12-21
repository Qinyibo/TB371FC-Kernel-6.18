#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== AudioPolicyManager::canBeSpatialized ==="
  grep -rn -n -A 45 "canBeSpatialized(" "$W/frameworks/av/services/audiopolicy/managerdefault" 2>/dev/null | head -n 90 || true

  echo "=== EffectConfig.cpp 75-150 ==="
  sed -n '75,150p' "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp"

  echo "=== EffectsFactoryHalAidl.cpp 279-360 ==="
  sed -n '279,360p' "$W/frameworks/av/media/libaudiohal/impl/EffectsFactoryHalAidl.cpp"

  echo "=== AudioPolicyEffects.cpp ctor (1-120) ==="
  sed -n '1,120p' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp"

  echo "=== frameworks/native/libs/shaders/shaders.cpp ==="
  sed -n '1,350p' "$W/frameworks/native/libs/shaders/shaders.cpp"

  echo "=== V08 memory & build log ==="
  free -h
  tail -n 15 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/audio_and_shaders_trace.txt" 2>&1
echo "OK"
