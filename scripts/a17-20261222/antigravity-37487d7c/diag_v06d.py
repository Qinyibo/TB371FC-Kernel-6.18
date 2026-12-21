"""Find exact reason Codec2InfoBuilder omitted c2.v4l2.* on V06."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
cmds = [
    ('BOOT_TIME_585', 'ps -A -o PID,ETIME,CMD | grep -E "c2-default|mediaserver|codeclist" || true'),
    ('FULL_LOG_1088', 'logcat -d -v time | grep -E "Codec2InfoBuilder|MediaCodecList|ComponentStore|V4L2|c2\\.v4l2|media_codecs" | head -n 90 || true'),
    ('C2_STORE_FULL', 'dumpsys android.hardware.media.c2.IComponentStore/default 2>&1 || true'),
    ('PLAYER_CODECS_COUNT', 'dumpsys media.player | grep -c "supports" || true; dumpsys media.player | grep -i "v4l2" || echo NO_V4L2_IN_PLAYER'),
    ('VENDOR_MEDIA_XML', 'cat /vendor/etc/media_codecs_c2.xml'),
    ('LOG_C2_ERR', 'logcat -d -b main,system | grep -E " 585 | 697 " | head -n 40 || true'),
    ('LOG_BEFORE_1099', 'logcat -d | grep -B 3 -A 3 "vp9.encoder" || true'),
]
for k, c in cmds:
    print(f'=== {k} ===')
    print(root(d.u, c))
