#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== free -h & V08 ==="
  free -h
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld' | head -n 10 || true
  wc -l /var/tmp/v08-jdsp-37487d7c/build.log || true
  tail -n 20 /var/tmp/v08-jdsp-37487d7c/build.log || true

  echo "=== renderengine LinearEffect callers ==="
  grep -rn -C 12 "buildLinearEffectUniforms" "$W/frameworks/native/libs/renderengine" 2>/dev/null | head -n 80 || true

  echo "=== AudioPolicyEffects postprocess music check ==="
  grep -rn -n -C 10 "addOutputSessionEffects\|mOutputStreams" "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | head -n 45 || true

  echo "=== Check MEDIA32 system_a file list / how system_a was built ==="
  grep -rn -E "libtonemap|surfaceflinger" "$W/device/lenovo/tb371fc" 2>/dev/null | head -n 30 || true
  ls -la "$W/out/soong/" | head -n 25 || true
} > "$S/le_and_postproc.txt" 2>&1
echo OK
