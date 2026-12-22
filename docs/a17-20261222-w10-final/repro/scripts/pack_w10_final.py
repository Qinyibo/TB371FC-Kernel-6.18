"""Pack W10-FINAL (clean cmd1 <= 511 B, cmd2 == '')."""
from pathlib import Path
import struct, sys, tempfile, subprocess as sp

E = Path('<PROJECT_ROOT>')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = W / 'boot-K2-W07-DPUFIX-03a01ab6.img'
assert sha(base.read_bytes()) == '03a01ab6e813ede925adc829d7d016c4c6afd8d6a8052022ce9bb4517c7fa644'
k = OUT / 'w10final-build/Image.gz'
assert k.exists()

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k)
    op = t / 'w10final.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    assert bs[:8] == b'ANDROID!'
    hdr_ver = struct.unpack_from('<I', bs, 40)[0]
    assert hdr_ver == 2, f'unexpected header version {hdr_ver}'
    cmd1_raw = bs[64:64+512]
    cmd2_raw = bs[608:608+1024]
    cmd1 = cmd1_raw.split(b'\0', 1)[0].decode('utf8')
    cmd2 = cmd2_raw.split(b'\0', 1)[0].decode('utf8')
    assert len(cmd1.encode('utf8')) <= 511, f'cmd1 too long: {len(cmd1)}'
    assert cmd2 == '', f'cmd2 non-empty: {cmd2!r}'
    h = sha(bs)
    fn = f'boot-W10-FINAL-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    (W / fn).write_bytes(bs)
    print('PACKED', fn, len(bs), h, f'hdr_v={hdr_ver} cmd1_len={len(cmd1)} cmd2_len={len(cmd2)}')
