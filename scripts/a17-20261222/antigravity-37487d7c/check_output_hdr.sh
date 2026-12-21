#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== Output.cpp 1550-1600 ==="
sed -n '1550,1600p' "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/Output.cpp"
echo "=== DisplayColorProfile.cpp 210-245 ==="
sed -n '210,245p' "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/DisplayColorProfile.cpp"
echo "=== SurfaceFlinger::setHdrMetadata / LayerState ==="
grep -rn 'eHdrMetadataChanged\|sDefaultMaxLumiance\|HdrMetadata::HDR10PLUS' "$W/frameworks/native/services/surfaceflinger/" "$W/frameworks/native/libs/gui/" | grep -v test | head -n 40
echo "=== Check RenderEngine LinearEffect input=BT2020_ITU_PQ ==="
grep -n -C 5 'HDR10\|maxDisplayLuminance\|hdr10Plus' "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/Output.cpp" | head -n 40
