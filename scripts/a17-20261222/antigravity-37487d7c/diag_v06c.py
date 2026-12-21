"""Inspect Codec2 IComponentStore/default and media_codecs xml on V06."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
cmds = [
    ('C2_DEV_VIDEO', 'ls -la /dev/video* 2>&1 || true'),
    ('LOG_1088_START', 'logcat -d | grep " 1088 " | head -n 55'),
    ('LOG_SKIP_CODEC', 'logcat -d | grep -iE "could not create|fail.*c2|c2\\.v4l2|ComponentStore|V4L2Component" | head -n 50 || true'),
    ('DUMPSYS_PLAYER_NAMES', 'dumpsys media.player | grep -E "Decoder \"|Encoder \"" || true'),
    ('MEDIA_CODECS_XML', 'ls -la /vendor/etc/media_codecs* 2>&1 || true; cat /vendor/etc/media_codecs*.xml 2>/dev/null | grep -i "v4l2" | head -n 30 || true'),
    ('C2_DEFAULT_DUMP', 'dumpsys android.hardware.media.c2.IComponentStore/default 2>&1 | head -n 30 || true'),
    ('LOG_585_ALL', 'logcat -d | grep " 585 " | head -n 40 || true'),
]
for k, c in cmds:
    print(f'=== {k} ===')
    print(root(d.u, c))
