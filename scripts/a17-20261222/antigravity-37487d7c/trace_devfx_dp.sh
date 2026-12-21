#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== DynamicsProcessing descriptor flags ==="
  grep -rn -C 6 "kDescriptor" "$W/hardware/interfaces/audio/aidl/default/dynamicsProcessing" 2>/dev/null | head -n 40 || true
  grep -rn -C 6 "POST_PROC\|INSERT" "$W/hardware/interfaces/audio/aidl/default/dynamicsProcessing" 2>/dev/null | head -n 30 || true

  echo "=== AudioFlinger Device Effects dump ==="
  grep -rn -n -C 15 "Device Effects:" "$W/frameworks/av/services/audioflinger" 2>/dev/null || true

  echo "=== AudioEffect::set AUDIO_SESSION_DEVICE / createEffect ==="
  grep -rn -n -C 10 "mDeviceEffects\|addDeviceEffect" "$W/frameworks/av/services/audioflinger" "$W/frameworks/av/services/audiopolicy/service/AudioPolicyService.cpp" 2>/dev/null | head -n 60 || true

  echo "=== SpatializerSw descriptor ==="
  grep -rn -C 8 "kDescriptor\|kSupported" "$W/hardware/interfaces/audio/aidl/default/spatializer" 2>/dev/null | head -n 50 || true

  echo "=== Audio HAL tb371fc source check ==="
  find "$W/hardware/interfaces/audio" -maxdepth 4 -iname '*tb371fc*' 2>/dev/null || true
  cat "$W/device/lenovo/tb371fc/audio/audio.mk" 2>/dev/null || true

  echo "=== V08 RAM & build status ==="
  free -h
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
  tail -n 15 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/devfx_and_dp_trace.txt" 2>&1
echo "OK"
