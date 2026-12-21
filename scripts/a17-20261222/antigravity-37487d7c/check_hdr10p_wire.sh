#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== Codec2Client::Component::queueToOutputSurface ==="
sed -n '3830,3910p' "$W/frameworks/av/media/codec2/hal/client/client.cpp"
echo "=== Surface.cpp queueBuffer hdrMetadata ==="
grep -n -C 8 'hdrMetadata\|mHdrMetadata' "$W/frameworks/native/libs/gui/Surface.cpp" | head -n 60
echo "=== LayerState::write / read hdrMetadata ==="
grep -n -C 8 'hdrMetadata' "$W/frameworks/native/libs/gui/LayerState.cpp" | head -n 55
echo "=== BLASTBufferQueue.cpp hdrMetadata ==="
grep -n -C 8 'HdrMetadata\|hdrMetadata' "$W/frameworks/native/libs/gui/BLASTBufferQueue.cpp" | head -n 45
echo "=== BufferQueueConsumer / BufferItem mHdrMetadata ==="
grep -rn 'mHdrMetadata' "$W/frameworks/native/libs/gui/" | grep -v test | head -n 35
