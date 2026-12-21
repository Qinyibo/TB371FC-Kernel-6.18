#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== LegacyGraphicsTracker.cpp 1200-1265 ==="
sed -n '1200,1265p' "$W/frameworks/av/media/codec2/hal/client/LegacyGraphicsTracker.cpp"
echo "=== LayerState.cpp hdrMetadata (compact) ==="
grep -n 'hdrMetadata' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== Surface.cpp hdrMetadata (compact) ==="
grep -n 'hdrMetadata\|HdrMetadata' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== Check LayerState::write/read for hdrMetadata ==="
sed -n '190,235p' "$W/frameworks/native/libs/gui/LayerState.cpp"
echo "=== SurfaceFlinger::setClientStateLocked / merge hdrMetadata ==="
grep -rn 'hdrMetadata' "$W/frameworks/native/services/surfaceflinger/FrontEnd/" | grep -v test
echo "=== BufferQueueProducer.cpp 1100-1125 ==="
sed -n '1100,1125p' "$W/frameworks/native/libs/gui/BufferQueueProducer.cpp"
