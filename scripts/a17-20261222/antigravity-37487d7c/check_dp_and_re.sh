#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== free -h & V08 ==="
  free -h
  wc -l /var/tmp/v08-jdsp-37487d7c/build.log || true
  tail -n 12 /var/tmp/v08-jdsp-37487d7c/build.log || true

  echo "=== DynamicsProcessing.cpp flags ==="
  grep -n -C 10 "kDescriptor\|kFlags\|Flags::" "$W/hardware/interfaces/audio/aidl/default/dynamicProcessing/DynamicsProcessing.cpp" | head -n 45 || true

  echo "=== DeviceEffectManager::checkEffectCompatibility ==="
  grep -n -A 25 "checkEffectCompatibility(" "$W/frameworks/av/services/audioflinger/DeviceEffectManager.cpp" || true

  echo "=== shaders.h ==="
  cat "$W/frameworks/native/libs/shaders/include/shaders/shaders.h"

  echo "=== SkiaRenderEngine.cpp buildLinearEffectUniforms callers ==="
  grep -n -C 12 "buildLinearEffectUniforms" "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" || true

  echo "=== SkiaRenderEngine.cpp where agtm is set on parameters ==="
  grep -n -C 8 "\.agtm" "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" || true

  echo "=== LayerFE.cpp LayerSettings creation ==="
  grep -n -C 8 "maxLuminanceNits" "$W/frameworks/native/services/surfaceflinger" -r 2>/dev/null | head -n 40 || true
} > "$S/dp_and_re_uniforms.txt" 2>&1
echo OK
