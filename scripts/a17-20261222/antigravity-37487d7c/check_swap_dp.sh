#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== free -h ==="
  free -h
  echo "=== soong procs ==="
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
  echo "=== build.log ==="
  wc -l /var/tmp/v08-jdsp-37487d7c/build.log || true
  tail -n 20 /var/tmp/v08-jdsp-37487d7c/build.log || true
  echo "=== DeviceEffectManager.cpp 260-340 ==="
  sed -n '260,340p' "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp"
  echo "=== dynamicProcessing dir ==="
  ls "$W/hardware/interfaces/audio/aidl/default/dynamicProcessing/"
  grep -n -C 8 "kDescriptor\|kFlags\|Flags::\|insert\|post" "$W/hardware/interfaces/audio/aidl/default/dynamicProcessing/DynamicsProcessingSw.cpp" 2>/dev/null | head -n 50 || true
  echo "=== onAudioSystemReady / initDefaultDeviceEffects callers ==="
  grep -n -C 5 "onAudioSystemReady" "$W/frameworks/av/services/audiopolicy/service/AudioPolicyService.cpp" "$W/frameworks/av/services/audioflinger/AudioFlinger.cpp" 2>/dev/null | head -n 40 || true
} > "$S/check_swap_dp.txt" 2>&1
echo OK
