"""Diagnose V06 c2.v4l2.hevc.decoder status."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
cmds = [
    ('PS_MEDIA', 'ps -A | grep -iE "c2|codec|media" || true'),
    ('LOG_C2', 'logcat -d | grep -iE "v4l2_codec2|DecodeInterface|DecodeComponent|HdrDynamic|media\\.c2|CANNOT LINK|dlopen|Codec2InfoBuilder|c2\\.v4l2" | tail -n 60 || true'),
    ('TOMBSTONES', 'ls -lt /data/tombstones/ | head -n 6'),
    ('CRASH_HEAD', 'logcat -d -b crash | head -n 60 || true'),
    ('DUMPSYS_PLAYER_C2', 'dumpsys media.player | grep -i "Decoder" | head -n 30 || true'),
    ('C2_STORE_DUMP', 'service list | grep -i c2 || true; lshal 2>&1 | grep -i c2 || true'),
]
for k, c in cmds:
    print(f'=== {k} ===')
    print(root(d.u, c))
