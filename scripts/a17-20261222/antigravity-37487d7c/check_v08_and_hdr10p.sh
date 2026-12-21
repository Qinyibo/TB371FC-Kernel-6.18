#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== V08 BUILD TAIL ==="
  tail -n 25 /var/tmp/v08-jdsp-37487d7c/build.log || true
  ps -eo pid,etime,stat,rss,comm | grep -E 'soong|ninja|siso|clang|lld|kati' | head -n 15 || true

  echo "=== CCodecBufferChannel.cpp 1820-1855 ==="
  sed -n '1820,1855p' "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp"

  echo "=== Surface.cpp 3060-3090 ==="
  sed -n '3060,3090p' "$W/frameworks/native/libs/gui/Surface.cpp"

  echo "=== Check shared libs depending on LayerSettings / librenderengine / libshaders / libtonemap ==="
  ls -la "$W/out/target/product/tb371fc/system/lib64/" | grep -E 'renderengine|compositionengine|tonemap|shaders' || true

  echo "=== Check SurfaceFlinger / hwui / other callers of buildLinearEffectUniforms ==="
  grep -rn "buildLinearEffectUniforms\|createLinearEffectShader" "$W/frameworks/native" "$W/frameworks/base/libs/hwui" 2>/dev/null | head -n 30 || true

  echo "=== Check LayerSettings::Buffer equality / print / copy sites ==="
  grep -rn "maxLuminanceNits" "$W/frameworks/native/libs/renderengine" "$W/frameworks/native/services/surfaceflinger" 2>/dev/null | head -n 30 || true
} > "$S/v08_and_hdr10p_flag_check.txt" 2>&1
echo OK
