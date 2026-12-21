"""Pack W07-RBT-NOCPUIDLE: W07-RBT-DUMP + single variable ' cpuidle.off=1' in cmd1."""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = OUT / 'boot-W07-RBTDUMP-b927916c.img'
orig = base.read_bytes()
assert sha(orig) == 'b927916c9de0d73d96be9de99d04709ba75a9aeb32223dd23905b0209564fd50'
c1 = orig[64:576].split(b'\0', 1)[0].decode('utf8')
c1_new = c1 + ' cpuidle.off=1'
assert len(c1_new) <= 511

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--cmdline') + 1] = c1_new
    op = t / 'nocpuidle.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    h = sha(bs)
    assert bs[64:576].split(b'\0', 1)[0].decode('utf8') == c1_new
    assert bs[608:1632].split(b'\0', 1)[0] == b''
    fn = f'boot-W07-RBT-NOCPUIDLE-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    print('PACKED', fn, len(bs), h, f'cmd1_len={len(c1_new)}')
