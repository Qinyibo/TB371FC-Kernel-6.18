"""Pack W07-RBT-DUMP: W07-CLEAN base + kernel_restart apexd kmsg dumper."""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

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
c1 = orig[64:576].split(b'\0', 1)[0].decode('utf8')
k = OUT / 'w07rbt-build/Image.gz'
assert k.exists()

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k)
    op = t / 'w07rbt.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    h = sha(bs)
    assert bs[64:576].split(b'\0', 1)[0].decode('utf8') == c1
    fn = f'boot-W07-RBTDUMP-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    (OUT / 'W07-RBTDUMP.json').write_text(json.dumps(dict(
        file=fn, bytes=len(bs), sha256=h, kernel_sha=sha(k.read_bytes()),
        build_id=(OUT / 'w07rbt-build/build-id').read_text().strip(),
    ), indent=2) + '\n')
    print('PACKED', fn, len(bs), h)
