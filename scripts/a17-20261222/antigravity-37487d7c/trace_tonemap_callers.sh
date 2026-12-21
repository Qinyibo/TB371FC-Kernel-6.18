#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== CALLERS OF libtonemap ==="
  grep -rn -E 'getToneMapper|libtonemap|generateTonemapGainShaderSkSL|lookupTonemapGain|tonemap::Metadata' \
    "$W/frameworks/native/libs" "$W/frameworks/native/services/surfaceflinger" 2>/dev/null | head -n 100 || true

  echo "=== SkiaRenderEngine.cpp lines 760-830 & 1825-1895 ==="
  sed -n '760,835p' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"
  echo "---"
  sed -n '1825,1895p' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"

  echo "=== LayerFE.cpp lines 260-320 ==="
  sed -n '260,320p' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp"

  echo "=== LayerSnapshot.cpp lines 520-650 ==="
  sed -n '520,650p' "$W/frameworks/native/services/surfaceflinger/FrontEnd/LayerSnapshot.cpp"

  echo "=== HdrMetadata.h & LayerState / BufferQueue HDR10+ ==="
  cat "$W/frameworks/native/libs/gui/include/gui/HdrMetadata.h"
  echo "--- BLASTBufferQueue / BufferItemConsumer / Layer handle hdrMetadata ---"
  grep -rn -E 'hdrMetadata|getHdrMetadata|mHdrMetadata|setHdrMetadata|HdrMetadata' \
    "$W/frameworks/native/libs/gui/BLASTBufferQueue.cpp" \
    "$W/frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp" \
    "$W/frameworks/native/services/surfaceflinger/Layer.cpp" \
    "$W/frameworks/native/services/surfaceflinger/TransactionCallbackInvoker.cpp" \
    "$W/frameworks/native/services/surfaceflinger/FrontEnd" 2>/dev/null | head -n 80 || true

  echo "=== LayerSettings.h ==="
  sed -n '1,180p' "$W/frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h"

  echo "=== frameworks/native/libs/shaders tonemap ==="
  grep -rn -E 'tonemap|2094|hdr10plus|agtm|Tonemap' "$W/frameworks/native/libs/shaders" 2>/dev/null | head -n 60 || true

  echo "=== check existing out/target/product/tb371fc/system.img & build/make ==="
  ls -lh "$W/out/target/product/tb371fc/"*.img 2>&1 || true
  tail -n 10 /var/tmp/v08-jdsp-37487d7c/build.log 2>&1 || true
} > "$S/tonemap_callers_trace.txt" 2>&1
echo "OK"
