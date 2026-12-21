"""Pack W04-DUMP (W02-REORDER ramdisk/DTB + W04 qcom-wdt dump Image.gz + open_timeout=60 in cmd1)."""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import parse, sha
from boot_pack import unpack

base = OUT / 'boot-W02-REORDER-68b879f4.img'
orig = base.read_bytes()
assert sha(orig) == '68b879f4ff66cff6c6257bbb23dc886cf24bbab93f857893761fdd93f600643b'
c1_orig = orig[64:576].split(b'\0', 1)[0].decode('utf8')
c1_w04 = c1_orig.replace('tb371fc.pon-bootloader=1 ', '').replace('watchdog.open_timeout=1120', 'watchdog.open_timeout=60')
assert len(c1_w04) <= 511 and 'watchdog.open_timeout=60' in c1_w04 and 'qcom_wdt.arm_at_probe=1' in c1_w04

k_w04 = OUT / 'w04-build/Image.gz'
assert k_w04.exists()
with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k_w04)
    opts[opts.index('--cmdline') + 1] = c1_w04
    op = t / 'w04.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes(); h = sha(bs)
    assert bs[64:576].split(b'\0', 1)[0].decode() == c1_w04
    assert bs[608:1632].split(b'\0', 1)[0] == b''
    fn = f'boot-W04-DUMP-{h[:8]}.img'
    (OUT / fn).write_bytes(bs)
    (OUT / 'W04-DUMP.json').write_text(json.dumps(dict(
        file=fn, bytes=len(bs), sha256=h, base=sha(orig),
        kernel_sha=sha(k_w04.read_bytes()),
        build_id=(OUT / 'w04-build/build-id').read_text().strip(),
        cmd1=c1_w04
    ), indent=2) + '\n')
    print('PACKED', fn, len(bs), h, f'cmd1_len={len(c1_w04)}')
