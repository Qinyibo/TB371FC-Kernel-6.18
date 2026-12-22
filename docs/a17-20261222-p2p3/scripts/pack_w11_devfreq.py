"""Pack W11-DEVFREQ (identical ramdisk/dtb/cmdline to W10-FINAL)."""
from pathlib import Path
import struct, sys, tempfile, subprocess as sp

E = Path('<PROJECT_ROOT>')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = W / 'boot-W10-FINAL-4995f8c0.img'
assert sha(base.read_bytes()) == '4995f8c017aca93de8a30a7e6b76621f6ea130617ff8ddb6a7f69f79eeb60aae'
k = OUT / 'w11devfreq-build/Image.gz'
assert k.exists()

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k)
    op = t / 'w11.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    assert bs[:8] == b'ANDROID!'
    hdr_ver = struct.unpack_from('<I', bs, 40)[0]
    assert hdr_ver == 2
    cmd1 = bs[64:64+512].split(b'\0', 1)[0].decode('utf8')
    cmd2 = bs[608:608+1024].split(b'\0', 1)[0].decode('utf8')
    assert len(cmd1.encode('utf8')) <= 511 and cmd2 == ''
    h = sha(bs)
    fn = f'boot-W11-DEVFREQ-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    (W / fn).write_bytes(bs)
    print('PACKED', fn, len(bs), h, f'hdr_v={hdr_ver} cmd1_len={len(cmd1)} cmd2_len={len(cmd2)}')
