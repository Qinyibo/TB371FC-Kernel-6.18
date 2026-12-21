#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== HdrMetadata.cpp 60-135 ==="
sed -n '60,135p' "$W/frameworks/native/libs/gui/HdrMetadata.cpp"
echo "=== SurfaceFlinger.cpp / OutputLayer.cpp / ScreenCaptureOutput.cpp ==="
grep -n -C 5 'hdrMetadata' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp"
echo "=== RequestedLayerState.cpp 100-125 & 730-760 ==="
sed -n '100,125p' "$W/frameworks/native/services/surfaceflinger/FrontEnd/RequestedLayerState.cpp"
echo "---"
sed -n '730,760p' "$W/frameworks/native/services/surfaceflinger/FrontEnd/RequestedLayerState.cpp"
echo "=== SurfaceFlinger/CompositionEngine/src/Output.cpp drawLayers ==="
grep -rn 'buildLinearEffectUniforms\|createLinearEffectShader\|generateClientCompositionRequests' "$W/frameworks/native/services/surfaceflinger/" "$W/frameworks/native/libs/renderengine/" | grep -v test
echo "=== Check LayerFE::prepareClientComposition ==="
grep -n 'hdrMetadata\|HdrMetadata\|HDR10PLUS\|hdr10Plus' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp"
echo "=== Check tonemap.cpp ToneMapper13::generateTonemapGainShaderSkSL ==="
sed -n '500,590p' "$W/frameworks/native/libs/tonemap/tonemap.cpp"
echo "=== Check CCodecBufferChannel.cpp:1716 ==="
grep -rn 'SurfaceQueueBufferInput' "$W/frameworks/native/libs/gui/" | grep -v test | head -n 20
