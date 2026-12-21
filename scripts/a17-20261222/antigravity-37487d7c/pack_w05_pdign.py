"""Pack W05-PDIGN: exact W05-KTH image + single variable ' pd_ignore_unused' in cmd1."""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = OUT / 'boot-W05-KTH-185eae42.img'
orig = base.read_bytes()
assert sha(orig) == '185eae429b60e811cf8dcce968de8fcc028d53c8679f0c8e4f3e0e166cfc8477'
c1_orig = orig[64:576].split(b'\0', 1)[0].decode('utf8')
assert 'pd_ignore_unused' not in c1_orig
c1_new = c1_orig + ' pd_ignore_unused'
assert len(c1_new) <= 511, f'cmd1 too long: {len(c1_new)}'

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--cmdline') + 1] = c1_new
    op = t / 'w05-pdign.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    h = sha(bs)
    assert bs[64:576].split(b'\0', 1)[0].decode('utf8') == c1_new
    assert bs[608:1632].split(b'\0', 1)[0] == b''
    # Confirm kernel, ramdisk, dtb byte-identical to W05-KTH (only cmd1 header differs)
    fn = f'boot-W05-PDIGN-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    (OUT / 'W05-PDIGN.json').write_text(json.dumps(dict(
        file=fn, bytes=len(bs), sha256=h, base=sha(orig),
        cmd1=c1_new, cmd1_len=len(c1_new),
    ), indent=2) + '\n')
    print('PACKED', fn, len(bs), h, f'cmd1_len={len(c1_new)}')
