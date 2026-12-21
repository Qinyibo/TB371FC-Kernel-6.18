#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Surface.h:105-145 ==="
sed -n '105,145p' "$W/frameworks/native/libs/gui/include/gui/Surface.h"
echo "=== 2. Surface.cpp:1615-1655 ==="
sed -n '1615,1655p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 3. Check SurfaceWrapper / LegacyGraphicsTracker WB_MEDIA_MIGRATION ==="
grep -rn 'WB_MEDIA_MIGRATION' "$W/frameworks/native/libs/gui/" "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp" "$W/frameworks/av/media/codec2/hal/client/output.cpp" | head -n 30
echo "=== 4. Check wb_media_migration flag definition ==="
grep -rn 'wb_media_migration' "$W/frameworks/native/libs/gui/" | grep -E 'aconfig|flag' | head -n 15
echo "=== 5. Check BufferQueueProducer.cpp hdrMetadata ==="
grep -n -C 5 'hdrMetadata' "$W/frameworks/native/libs/gui/BufferQueueProducer.cpp"
echo "=== 6. Check libgui.so & SurfaceFlinger dynamic symbols ==="
ls -la "$W/out/target/product/tb371fc/system/lib64/libgui.so"
echo "=== 7. Check Surface::queueBuffer caller in LegacyGraphicsTracker ==="
grep -n -C 10 'queueBuffer(' "$W/frameworks/av/media/codec2/hal/client/LegacyGraphicsTracker.cpp" | head -n 30
