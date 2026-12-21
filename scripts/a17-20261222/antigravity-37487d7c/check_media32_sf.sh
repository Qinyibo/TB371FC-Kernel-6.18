#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
SYSIMG=/mnt/e/TB371FC-Recovered-20261217/system_a.img
OUT_SF="$W/out/target/product/tb371fc/system/bin/surfaceflinger"
{
  echo "=== MEDIA32 system_a.img filesystem ==="
  file "$SYSIMG" 2>&1 || true
  blkid "$SYSIMG" 2>&1 || true
  /usr/bin/dump.erofs "$SYSIMG" 2>&1 || true
  tune2fs -l "$SYSIMG" 2>&1 | head -n 35 || true

  echo "=== Compare MEDIA32 surfaceflinger vs out/ surfaceflinger ==="
  MNT=/tmp/m32_mnt_37487d7c
  mkdir -p "$MNT"
  if mount -o loop,ro "$SYSIMG" "$MNT" 2>/dev/null; then
    M32_SF="$MNT/system/bin/surfaceflinger"
    test -f "$M32_SF" || M32_SF="$MNT/bin/surfaceflinger"
    ls -la "$M32_SF" "$OUT_SF"
    sha256sum "$M32_SF" "$OUT_SF"
    echo "--- NEEDED diff ---"
    readelf -d "$M32_SF" | grep NEEDED > /tmp/n_m32.txt
    readelf -d "$OUT_SF" | grep NEEDED > /tmp/n_out.txt
    diff -u /tmp/n_m32.txt /tmp/n_out.txt || true
    echo "--- undefined dynamic symbols diff ---"
    nm -D --undefined-only "$M32_SF" | awk '{print $2}' | sort -u > /tmp/u_m32.txt
    nm -D --undefined-only "$OUT_SF" | awk '{print $2}' | sort -u > /tmp/u_out.txt
    wc -l /tmp/u_m32.txt /tmp/u_out.txt
    diff -u /tmp/u_m32.txt /tmp/u_out.txt | head -n 40 || true
    echo "--- build-id ---"
    readelf -n "$M32_SF" | grep -A 2 'Build ID' || true
    readelf -n "$OUT_SF" | grep -A 2 'Build ID' || true
    echo "--- selinux root ---"
    ls -ldZ "$MNT/system/bin/surfaceflinger" "$MNT/bin/surfaceflinger" 2>&1 || true
    umount "$MNT"
  else
    echo "mount MEDIA32 failed"
  fi
  rmdir "$MNT" 2>/dev/null || true

  echo "=== RuntimeEffectManager.h / SkiaRenderEngine.h / ClientCompositionRequestCache.cpp ==="
  grep -n -C 8 "createLinearEffectShader" "$W/frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.h" "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" || true
  echo "--- ClientCompositionRequestCache.cpp 1-80 ---"
  sed -n '1,80p' "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/ClientCompositionRequestCache.cpp"
  echo "--- SkiaRenderEngine.cpp DrawImage parameters struct ---"
  grep -n -C 12 "std::optional<skhdr::AdaptiveGlobalToneMap> agtm" "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" || true
  echo "--- Check tonemap_test.cpp + shaders_test.cpp existence & LayerFE.cpp ---"
  grep -n -C 10 "layerSettings.source.buffer.maxLuminanceNits" "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp" || true
  echo "--- Check SkiaRenderEngine.cpp call to createLinearEffectShader ---"
  grep -n -C 18 "createLinearEffectShader(" "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" || true
} > "$S/media32_and_sf_sites.txt" 2>&1
echo OK
