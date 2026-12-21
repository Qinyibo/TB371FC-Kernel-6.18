#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== CCodecBufferChannel 1740-1795 (where hdrDynamicInfo is read!) ==="
sed -n '1740,1795p' "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp"
echo "=== grep hdrDynamicInfo in CCodecBufferChannel ==="
grep -n -C 4 'hdrDynamicInfo\|HDR_DYNAMIC_METADATA' "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp"
echo "=== grep hdr10plus / hdrMetadata in LayerSnapshot & SurfaceFlinger ==="
grep -rn 'hdrMetadata' "$W/frameworks/native/services/surfaceflinger/" | grep -v test | head -n 45
echo "=== grep HDR10PLUS in gui/ ==="
grep -rn 'HDR10PLUS\|hdr10plus' "$W/frameworks/native/libs/gui/" | grep -v test | head -n 30
echo "=== grep tonemapStrategy / TonemapStrategy in SF ==="
grep -rn 'tonemapStrategy\|TonemapStrategy' "$W/frameworks/native/services/surfaceflinger/" "$W/frameworks/native/libs/renderengine/" | grep -v test | head -n 30
