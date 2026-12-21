"""Inspect live vendor/build.prop and libv4l2_codec2_components.so."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
print('=== vendor/build.prop audio/spatial/hdr ===')
print(root(d.u, 'grep -n -i -E "audio|spatial|hdr" /vendor/build.prop || true'))
print('=== vendor/build.prop tail ===')
print(root(d.u, 'tail -n 20 /vendor/build.prop'))
print('=== libv4l2 live ===')
print(root(d.u, 'ls -laZ /vendor/lib64/libv4l2_codec2_components.so; sha256sum /vendor/lib64/libv4l2_codec2_components.so'))
print('=== libv4l2 NEEDED ===')
print(root(d.u, 'which readelf >/dev/null && readelf -d /vendor/lib64/libv4l2_codec2_components.so | grep NEEDED || echo NO_READELF'))
print('=== surfaceflinger live sha ===')
print(root(d.u, 'ls -laZ /system/bin/surfaceflinger; sha256sum /system/bin/surfaceflinger; ls -laZ /system/lib64/libtonemap.so /system/lib64/librenderengine.so 2>&1 || true'))
