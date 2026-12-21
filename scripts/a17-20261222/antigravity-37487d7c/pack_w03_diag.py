"""Pack W03-DIAG (W02-REORDER ramdisk/DTB + W03 qcom_wdt.arm_at_probe Image.gz + open_timeout=120 in cmd1)
and also pack zero-compile cmd1 variants: W02-NOKASLR and W02-NOCPUIDLE (based on W02-REORDER).
"""
from pathlib import Path
import json, sys, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import parse, sha
from boot_pack import unpack

# Base on W02-REORDER so ktz8866 + panel load BEFORE pcie/mhi/ath11k
base = OUT / 'boot-W02-REORDER-68b879f4.img'
orig = base.read_bytes()
assert sha(orig) == '68b879f4ff66cff6c6257bbb23dc886cf24bbab93f857893761fdd93f600643b'
obj = parse(orig)

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    ci = opts.index('--cmdline')
    cmd_full = opts[ci + 1]
    # boot_img_hdr_v2: cmd1 is max 511 bytes; ABL ignores extra_cmdline (cmd2)
    # boot_img_hdr_v2: read cmd1 (64..576) and extra_cmdline (608..1632) directly
    cmd1_orig = orig[64:576].split(b'\0', 1)[0].decode('utf8')
    cmd2_orig = orig[608:1632].split(b'\0', 1)[0].decode('utf8')
    assert 'watchdog.open_timeout=1120' in cmd1_orig
    assert cmd_full == cmd1_orig + cmd2_orig or cmd_full == cmd1_orig + ' ' + cmd2_orig or cmd1_orig in cmd_full
    print(f'cmd1_orig len={len(cmd1_orig)}: {cmd1_orig}')
    print(f'cmd2_orig len={len(cmd2_orig)}: {cmd2_orig}')

    # Strip dead `tb371fc.pon-bootloader=1 ` (25 B, nonexistent in ACK 6.18) ONLY to make room in 511 B cmd1;
    # drop ignored cmd2 so mkbootimg never pulls `mpfs.mount=0` bytes into cmd1!
    cmd1_room = cmd1_orig.replace('tb371fc.pon-bootloader=1 ', '')
    assert 'tb371fc.pon-bootloader=1' not in cmd1_room
    assert cmd1_room.endswith(' devt')

    # 1) W03-DIAG
    k_w03 = OUT / 'w03-build/Image.gz'
    if k_w03.exists():
        cmd1_w03 = cmd1_room.replace('watchdog.open_timeout=1120', 'watchdog.open_timeout=120')
        assert len(cmd1_w03) <= 511, f'cmd1 too long: {len(cmd1_w03)}'
        opts_w03 = opts.copy()
        opts_w03[opts_w03.index('--kernel') + 1] = str(k_w03)
        opts_w03[ci + 1] = cmd1_w03
        out_p = t / 'w03.img'
        sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts_w03, '-o', out_p], check=True)
        bs = out_p.read_bytes(); h = sha(bs)
        hdr_cmd1 = bs[64:576].split(b'\0', 1)[0].decode()
        hdr_cmd2 = bs[608:1632].split(b'\0', 1)[0].decode()
        assert hdr_cmd1 == cmd1_w03 and hdr_cmd2 == ''
        assert 'watchdog.open_timeout=120' in hdr_cmd1 and 'qcom_wdt.arm_at_probe=1' in hdr_cmd1
        fn = f'boot-W03-DIAG-{h[:8]}.img'
        (OUT / fn).write_bytes(bs)
        (OUT / 'W03-DIAG.json').write_text(json.dumps(dict(
            file=fn, bytes=len(bs), sha256=h, base=sha(orig),
            kernel_sha=sha(k_w03.read_bytes()),
            build_id=(OUT / 'w03-build/build-id').read_text().strip(),
            cmd1=hdr_cmd1
        ), indent=2) + '\n')
        print('PACKED', fn, len(bs), h, f'cmd1_len={len(hdr_cmd1)}')

    # 2) Zero-compile variants in cmd1
    for tag, extra in [('NOKASLR', 'nokaslr'), ('NOCPUIDLE', 'cpuidle.off=1')]:
        c1 = cmd1_room + ' ' + extra
        assert len(c1) <= 511, f'{tag} cmd1 too long: {len(c1)}'
        o2 = opts.copy()
        o2[ci + 1] = c1
        op = t / f'{tag}.img'
        sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *o2, '-o', op], check=True)
        bs = op.read_bytes(); h = sha(bs)
        hdr_c1 = bs[64:576].split(b'\0', 1)[0].decode()
        hdr_c2 = bs[608:1632].split(b'\0', 1)[0].decode()
        assert hdr_c1 == c1 and hdr_c2 == ''
        fn = f'boot-W02-{tag}-{h[:8]}.img'
        (OUT / fn).write_bytes(bs)
        print('PACKED', fn, len(bs), h, f'cmd1_len={len(hdr_c1)}')
