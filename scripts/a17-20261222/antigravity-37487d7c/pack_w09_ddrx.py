"""Pack W09-DDRX: W07-CLEAN base + DDR MSG_RAM stats + BCM ring + timeline snaps + non-hoisted BW/memtest."""
from pathlib import Path
import sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = W / 'boot-K2-W07-DPUFIX-03a01ab6.img'
orig = base.read_bytes()
assert sha(orig) == '03a01ab6e813ede925adc829d7d016c4c6afd8d6a8052022ce9bb4517c7fa644'
k = OUT / 'w09ddrx-build/Image.gz'
assert k.exists()

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k)
    op = t / 'w09ddrx.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    h = sha(bs)
    fn = f'boot-W09-DDRX-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    print('PACKED', fn, len(bs), h)
