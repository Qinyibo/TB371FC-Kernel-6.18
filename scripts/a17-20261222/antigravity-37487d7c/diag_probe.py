"""Check why Hdr10pProbe MediaCodec transitioned to Released state."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
print('=== LOGCAT CODEC ===')
print(root(d.u, 'logcat -d | grep -iE "CCodec|V4L2Decode|DecodeComponent|MediaCodec|c2\\.v4l2|OMX|Codec2" | tail -n 60'))
print('=== TOMBSTONES ===')
print(root(d.u, 'ls -lt /data/tombstones/ | head -n 6'))
print('=== PS c2-default ===')
print(root(d.u, 'ps -A -o PID,NAME | grep -E "c2-default|media"'))
