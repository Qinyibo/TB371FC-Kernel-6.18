#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Surface.cpp:1440-1505 ==="
sed -n '1440,1505p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 2. RequestedLayerState.cpp ALL eHdrMetadataChanged / hdrMetadata ==="
grep -n -C 5 'hdrMetadata\|HdrMetadata' "$W/frameworks/native/services/surfaceflinger/FrontEnd/RequestedLayerState.cpp"
echo "=== 3. LayerState.cpp::write hdrMetadata & read hdrMetadata ==="
sed -n '145,156p' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "---"
sed -n '328,340p' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== 4. SurfaceFlinger/SurfaceFlinger.cpp::applyTransactionState / LayerFE::prepareClientCompositionLayerSettings callers ==="
grep -rn 'prepareClientCompositionLayerSettings\|prepareClientComposition(' "$W/frameworks/native/services/surfaceflinger/" | grep -v test | head -n 25
echo "=== 5. SkiaRenderEngine.cpp:760-800 ==="
sed -n '760,800p' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"
echo "=== 6. LayerSettings.h & ClientCompositionRequestCache.cpp (did we miss copy/hash?) ==="
grep -rn 'maxLuminanceNits' "$W/frameworks/native/" | grep -v test | head -n 30
