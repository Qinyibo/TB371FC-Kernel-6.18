#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== AudioPolicyService.cpp 340-390 ==="
  sed -n '340,390p' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyService.cpp"
  echo "=== Spatializer.cpp 250-380 ==="
  sed -n '250,380p' "$W/frameworks/av/services/audiopolicy/service/Spatializer.cpp"
  echo "=== AudioPolicyEffects.cpp 800-910 ==="
  sed -n '800,910p' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp"
  echo "=== EffectConfig.cpp 190-270 ==="
  sed -n '190,270p' "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp"
  echo "=== EffectsFactoryHalAidl getProcessings ==="
  grep -rn -n -A 20 "getProcessings" "$W/frameworks/av/media/libaudiohal/impl" 2>/dev/null | head -n 60 || true
  echo "=== EffectConfig getDeviceEffects / parse ==="
  grep -rn -n -C 5 "deviceEffects" "$W/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 40 || true
  echo "=== EffectsFactoryImpl getProcessings ==="
  grep -rn -n -A 20 "getProcessings\|getDescriptor\|deviceEffects" "$W/hardware/interfaces/audio/aidl/default/EffectFactory.cpp" 2>/dev/null | head -n 50 || true
  echo "=== V08 BUILD LOG ==="
  tail -n 20 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
} > "$S/audio_v07_exact_rootcause.txt" 2>&1
echo "OK"
