#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== OutputBufferQueue::outputBuffer ==="
grep -rn -A 35 'outputBuffer(' "$W/frameworks/av/media/codec2/hal/client/" | grep -A 35 'C2ConstGraphicBlock' | head -n 65
echo "=== Surface.cpp::queueBuffer (1450-1540) ==="
sed -n '1450,1540p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== LayerState.cpp 1050-1085 ==="
sed -n '1050,1085p' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== LayerState.cpp write/read hdrMetadata ==="
grep -n -C 5 'hdrMetadata' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== SkiaRenderEngine.cpp::drawLayers HDR/BT2020/tonemap check ==="
grep -n -C 6 'createLinearEffectShader\|hdr10Plus\|getHdrRenderType' "$W/frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp"
echo "=== shaders.cpp buildLinearEffectUniforms / buildLinearEffectSkSL ==="
sed -n '280,340p' "$W/frameworks/native/libs/shaders/shaders.cpp"
