#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== SpatializerSw.cpp process body ==="
  tail -n 90 "$W/hardware/interfaces/audio/aidl/default/spatializer/SpatializerSw.cpp"

  echo "=== DynamicsProcessing AIDL flags ==="
  DP_DIR=$(find "$W/hardware/interfaces/audio/aidl/default" -maxdepth 2 -iname '*dynamics*' | head -n 1 || true)
  echo "DP_DIR=$DP_DIR"
  if [ -n "$DP_DIR" ]; then
    grep -rn -C 5 "Flags\|POST_PROC\|INSERT" "$DP_DIR" 2>/dev/null | head -n 40 || true
  fi

  echo "=== DeviceEffectManager.cpp 1-160 ==="
  sed -n '1,160p' "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp"

  echo "=== Check AudioFlinger::createEffect for AUDIO_SESSION_DEVICE ==="
  grep -rn -n -C 12 "mDeviceEffectManager" "$W/frameworks/av/services/audioflinger/AudioFlinger.cpp" | head -n 60 || true

  echo "=== Check tb371fc audio service source (where does android.hardware.audio.service-aidl.tb371fc come from?) ==="
  grep -rn "android.hardware.audio.service-aidl.tb371fc" "$W/device/lenovo/tb371fc" "$W/hardware" 2>/dev/null | head -n 20 || true

  echo "=== Check AudioPolicyEffects::initDefaultDeviceEffects call site ==="
  grep -rn -n "initDefaultDeviceEffects\|onAudioSystemReady" "$W/frameworks/av/services/audiopolicy" "$W/frameworks/av/services/audioflinger" 2>/dev/null | head -n 30 || true

  echo "=== Check V08 build RAM/Swap/log ==="
  free -h
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
  wc -l /var/tmp/v08-jdsp-37487d7c/build.log
  tail -n 20 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/dp_spat_devmgr.txt" 2>&1
echo "OK"
