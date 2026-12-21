#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
mkdir -p "$S/tonemap_src"
cp "$W/frameworks/native/libs/tonemap/include/tonemap/tonemap.h" "$S/tonemap_src/"
cp "$W/frameworks/native/libs/tonemap/tonemap.cpp" "$S/tonemap_src/"
cp "$W/frameworks/native/libs/tonemap/tests/tonemap_test.cpp" "$S/tonemap_src/"
cp "$W/frameworks/native/libs/tonemap/Android.bp" "$S/tonemap_src/"
cp "$W/frameworks/native/libs/tonemap/tests/Android.bp" "$S/tonemap_src/tests_Android.bp"

{
  echo "=== minigbm Mapper.cpp 2094 ==="
  grep -n -C 5 -E 'SMPTE2094_40|SMPTE2094_50|smpte2094' "$W/external/minigbm/cros_gralloc/mapper_stablec/Mapper.cpp" || true

  echo "=== SF / gui / renderengine HdrMetadata & hdr10plus & 2094 ==="
  grep -rn -E 'getHdr10Plus|hdr10plus|getHdrMetadata|hdrMetadata|getSmpte2094_50|setSmpte2094_50|Smpte2094_40|SMPTE2094_40' \
    "$W/frameworks/native/libs/gui/BLASTBufferQueue.cpp" \
    "$W/frameworks/native/libs/gui/BufferQueueConsumer.cpp" \
    "$W/frameworks/native/libs/gui/Surface.cpp" \
    "$W/frameworks/native/services/surfaceflinger/FrontEnd" \
    "$W/frameworks/native/services/surfaceflinger/Layer.cpp" \
    "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp" \
    "$W/frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h" \
    "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp" \
    "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.h" 2>/dev/null | head -n 160 || true

  echo "=== surfaceflinger baseline check ==="
  ls -la "$W/out/target/product/tb371fc/system/bin/surfaceflinger" \
         "$W/out/target/product/tb371fc/system/lib64/libgui.so" \
         "$W/out/target/product/tb371fc/system/lib64/libui.so" 2>&1 || true
  sha256sum "$W/out/target/product/tb371fc/system/bin/surfaceflinger" \
            "$W/out/target/product/tb371fc/system/lib64/libgui.so" \
            "$W/out/target/product/tb371fc/system/lib64/libui.so" 2>&1 || true

  echo "=== check existing E:/TB371FC-Recovered-20261217/system_a.img ==="
  ls -lh /mnt/e/TB371FC-Recovered-20261217/system_a.img 2>&1 || true

  echo "=== check if skia has any st2094-40 / hdr10plus / agtm ==="
  grep -rn -E 'st2094|2094_40|2094-40|hdr10plus|AdaptiveGlobalToneMap' "$W/external/skia/include/private" "$W/external/skia/src/codec" "$W/external/skia/src/core" 2>/dev/null | head -n 40 || true
} > "$S/st2094_40_deep_trace.txt" 2>&1
echo "STAGED_OK"
