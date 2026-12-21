#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Surface.h:105-145 ==="
sed -n '105,145p' "$W/frameworks/native/libs/gui/include/gui/Surface.h"
echo "=== 2. Surface.cpp:1615-1655 ==="
sed -n '1615,1655p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 3. Surface.cpp:1505-1540 ==="
sed -n '1505,1540p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 4. Check WB_MEDIA_MIGRATION flag value in out/soong ==="
grep -rn 'wb_media_migration' "$W/out/soong/" "$W/frameworks/native/libs/gui/" "$W/frameworks/av/media/codec2/" 2>/dev/null | head -n 30
echo "=== 5. Check SurfaceWrapper::queueBuffer & LegacyGraphicsTracker::render ==="
grep -rn -A 25 'queueBuffer(' "$W/frameworks/av/media/codec2/hal/client/" | grep -E 'hdrMetadata|SurfaceQueueBufferInput|surface->queueBuffer' | head -n 30
echo "=== 6. Check surfaceflinger/FrontEnd/LayerSnapshot.cpp:525-545 & OutputLayer.cpp ==="
sed -n '1,40p' "$W/frameworks/native/libs/gui/BufferQueueProducer.cpp" | head -n 5
grep -n -C 5 'hdrMetadata' "$W/frameworks/native/libs/gui/BufferQueueProducer.cpp"
echo "=== 7. Check libgui.so location in MEDIA32 ==="
ls -la "$W/out/target/product/tb371fc/system/lib64/libgui.so" 2>&1 || true
