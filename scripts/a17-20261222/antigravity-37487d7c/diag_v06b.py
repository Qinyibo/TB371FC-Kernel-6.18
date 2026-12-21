"""Check why c2-default-service did not expose c2.v4l2.* decoders."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
for label, cmd in [
    ('MAPS_585', 'cat /proc/585/maps | grep -i v4l2 || echo NO_V4L2_MAPPED'),
    ('LS_V4L2', 'ls -laZ /vendor/lib64/libv4l2_codec2*'),
    ('LOG_1088', 'logcat -d --pid=1088 | grep -iE "v4l2|c2|codec|fail|err" | head -n 45 || true'),
    ('DMESG_MEDIA', 'dmesg | grep -iE "media\\.c2|v4l2_codec2|libv4l2|venus|c2-default" | tail -n 20 || true'),
    ('TEST_DLOPEN', 'cat /vendor/bin/hw/android.hardware.media.c2-default-service >/dev/null; strings /vendor/lib64/libv4l2_codec2_components.so | grep -m 5 "hdr-dynamic\|C2StreamHdrDynamic" || true'),
]:
    print(f'=== {label} ===')
    print(root(d.u, cmd))
