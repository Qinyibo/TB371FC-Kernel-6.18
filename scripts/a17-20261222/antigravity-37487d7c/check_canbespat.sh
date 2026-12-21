#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== canBeSpatializedInt ==="
  grep -rn -n -A 60 "canBeSpatializedInt(" "$W/frameworks/av/services/audiopolicy/managerdefault/AudioPolicyManager.cpp" 2>/dev/null || true

  echo "=== EffectConfig.cpp parseProcessing (250-340) ==="
  sed -n '250,340p' "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp"

  echo "=== EffectFactory.cpp 100-145 ==="
  sed -n '100,145p' "$W/hardware/interfaces/audio/aidl/default/EffectFactory.cpp"

  echo "=== IFactory.aidl ==="
  cat "$W/hardware/interfaces/audio/aidl/android/hardware/audio/effect/IFactory.aidl"

  echo "=== Check EffectsFactoryHalAidl ctor ==="
  sed -n '1,80p' "$W/frameworks/av/media/libaudiohal/impl/EffectsFactoryHalAidl.cpp"

  echo "=== vmstat / V08 ==="
  free -h
  vmstat 1 2
  tail -n 10 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/canbespat_and_vmstat.txt" 2>&1
echo "OK"
