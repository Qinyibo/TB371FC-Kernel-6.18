"""Pack clean production W07-CLEAN: W02 ramdisk/DTB + W07 Image.gz (dpu_kms fix only) + clean cmd1."""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import sha
from boot_pack import unpack

base = W / 'w02/boot-K2-W02-e3380fad.img'
orig = base.read_bytes()
assert sha(orig) == 'e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7'
c1_orig = orig[64:576].split(b'\0', 1)[0].decode('utf8')
c1_clean = (
    c1_orig
    .replace('tb371fc.pon-bootloader=1 ', '')
    .replace('qcom_wdt.arm_at_probe=1 ', '')
    .replace('watchdog.open_timeout=1120 ', '')
)
assert c1_clean.endswith(' devt')
c1_clean = c1_clean[:-5]
assert len(c1_clean) <= 511
for bad in ('arm_at_probe', 'open_timeout', 'pon-bootloader', 'devt', 'pd_ignore_unused'):
    assert bad not in c1_clean, bad

k_w07 = OUT / 'w07-build/Image.gz'
assert k_w07.exists()

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    opts[opts.index('--kernel') + 1] = str(k_w07)
    opts[opts.index('--cmdline') + 1] = c1_clean
    op = t / 'w07.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', op], check=True)
    bs = op.read_bytes()
    h = sha(bs)
    assert bs[64:576].split(b'\0', 1)[0].decode('utf8') == c1_clean
    assert bs[608:1632].split(b'\0', 1)[0] == b''
    fn = f'boot-K2-W07-DPUFIX-{h[:8]}.img'
    (W / fn).write_bytes(bs)
    (OUT / 'W07-CLEAN.json').write_text(json.dumps(dict(
        file=str(W / fn), bytes=len(bs), sha256=h, base=sha(orig),
        kernel_sha=sha(k_w07.read_bytes()),
        build_id=(OUT / 'w07-build/build-id').read_text().strip(),
        cmd1=c1_clean, cmd1_len=len(c1_clean),
    ), indent=2) + '\n')
    print('PACKED', fn, len(bs), h, f'cmd1_len={len(c1_clean)}')
    print('CMD1:', c1_clean)
