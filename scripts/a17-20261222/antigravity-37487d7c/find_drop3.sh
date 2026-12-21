#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== GraphicsTracker::render ==="
grep -rn -A 50 'GraphicsTracker::render(' "$W/frameworks/av/media/codec2/" | head -n 60
echo "=== SurfaceWrapper::queueBuffer ==="
grep -rn -A 45 'SurfaceWrapper::queueBuffer(' "$W/frameworks/av/media/codec2/" | head -n 50
echo "=== LayerState.cpp::write/read hdrMetadata ==="
grep -n -C 8 'hdrMetadata' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== SurfaceFlinger LayerFE prepareClientComposition ==="
grep -n -C 10 'hdrMetadata\|prepareClientCompositionLayerSettings' "$W/frameworks/native/services/surfaceflinger/LayerFE.cpp" | head -n 50
echo "=== Output.cpp drawLayers / genClientComp ==="
grep -rn -C 5 'hdr10plus\|HDR10PLUS' "$W/frameworks/native/services/surfaceflinger/" | grep -v test
