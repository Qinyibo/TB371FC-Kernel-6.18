#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. QueueBufferInput setters in IGraphicBufferProducer.h ==="
sed -n '395,465p' "$W/frameworks/native/libs/gui/include/gui/IGraphicBufferProducer.h"
echo "=== 2. SurfaceWrapper::queueBuffer in output.cpp / headers ==="
grep -rn -A 25 'queueBuffer(' "$W/frameworks/av/media/codec2/hal/client/output.cpp" | head -n 45
echo "=== 3. Check SurfaceWrapper header ==="
grep -rn -C 8 'SurfaceQueueBufferInput' "$W/frameworks/av/media/codec2/" | head -n 35
echo "=== 4. Check 32-bit libgui.so ==="
ls -la "$W/out/target/product/tb371fc/system/lib/libgui.so" "$W/out/target/product/tb371fc/system/lib64/libgui.so" 2>&1 || true
echo "=== 5. Check Surface.cpp:1485-1505 & queueBuffers ==="
sed -n '1680,1715p' "$W/frameworks/native/libs/gui/Surface.cpp"
echo "=== 6. Check C2 / Surface::setBuffersHdr10PlusMetadata callers ==="
grep -rn 'setBuffersHdr10PlusMetadata\|NATIVE_WINDOW_SET_BUFFERS_SMPTE2094' "$W/frameworks/av/media/codec2/" "$W/frameworks/native/libs/gui/" | head -n 20
