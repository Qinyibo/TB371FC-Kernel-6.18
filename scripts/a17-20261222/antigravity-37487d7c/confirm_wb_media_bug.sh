#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. output.cpp:300-360 ==="
sed -n '300,360p' "$W/frameworks/av/media/codec2/hal/client/output.cpp"
echo "=== 2. libgui_flags.aconfig:50-75 ==="
sed -n '50,75p' "$W/frameworks/native/libs/gui/libgui_flags.aconfig"
echo "=== 3. Check if Surface::queueBuffer(GraphicBuffer, SurfaceQueueBufferInput) is exported in MEDIA32 libgui.so ==="
TMP=$(mktemp -d /var/tmp/libguichk.XXXXXX)
trap 'cd /; umount "$TMP/sys" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/sys"
mount -t erofs -o loop,ro,nodev,nosuid,noexec /mnt/e/TB371FC-Recovered-20261217/system_a.img "$TMP/sys"
ls -la "$TMP/sys/system/lib64/libgui.so" "$W/out/target/product/tb371fc/system/lib64/libgui.so"
sha256sum "$TMP/sys/system/lib64/libgui.so" "$W/out/target/product/tb371fc/system/lib64/libgui.so"
readelf --dyn-syms -W "$TMP/sys/system/lib64/libgui.so" | grep -E 'queueBuffer.*SurfaceQueueBufferInput|queueBufferImpl' | head -n 10
echo "=== 4. Check CCodecBufferChannel & SurfaceQueueBufferInput ==="
grep -rn 'queueBufferImpl\|maybeSurfaceInput' "$W/frameworks/native/libs/gui/" | head -n 20
echo "=== 5. Check LayerSettings / HdrMetadata in libgui/libui ==="
grep -n -C 8 'void Surface::queueBuffer' "$W/frameworks/native/libs/gui/Surface.cpp" | head -n 25
echo "=== 6. Check QueueBufferInput members in IGraphicBufferProducer.h ==="
grep -n -C 15 'struct QueueBufferInput' "$W/frameworks/native/libs/gui/include/gui/IGraphicBufferProducer.h" | head -n 35
