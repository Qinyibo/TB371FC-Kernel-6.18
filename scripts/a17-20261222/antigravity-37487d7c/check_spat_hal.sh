#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== getSpatializerOutputProfile ==="
  grep -rn -n -A 45 "getSpatializerOutputProfile(" "$W/frameworks/av/services/audiopolicy/managerdefault" 2>/dev/null || true

  echo "=== device/lenovo/tb371fc audio HAL files ==="
  find "$W/device/lenovo/tb371fc" -maxdepth 4 -iname '*audio*' 2>/dev/null || true

  echo "=== AudioPolicyEffects::loadDeviceProcessingChain / createEffect check ==="
  grep -rn -n -C 8 "AUDIO_SESSION_DEVICE" "$W/frameworks/av/services/audioflinger" "$W/frameworks/av/services/audiopolicy" 2>/dev/null | head -n 60 || true

  echo "=== EffectsFactoryHalAidl mAidlProcessings ==="
  grep -rn -n -C 5 "mAidlProcessings" "$W/frameworks/av/media/libaudiohal/impl" 2>/dev/null | head -n 40 || true

  echo "=== V08 swap & log ==="
  free -h
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
  tail -n 15 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/spat_and_audio_hal.txt" 2>&1
echo "OK"
