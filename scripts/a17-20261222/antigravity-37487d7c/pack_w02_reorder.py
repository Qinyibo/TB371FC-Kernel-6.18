"""Build W02-REORDER (fastboot-boot diagnostic image, NO flash) from W02:
- Same kernel Image.gz, same DTB, same 106+15 modules, same 196 ramdisk members
- Reorders lib/modules/modules.load: ktz8866 + panel + nt36523_ts FIRST;
  pci-pwrctrl-pwrseq, mhi, qrtr-mhi, ath11k, ath11k_pci, hci_uart LAST
- Appends `ignore_loglevel` to extra_cmdline (console=tty0 already there)
- Strict dependency-order check via ELF modinfo + empty round-trip check
"""
from pathlib import Path
import sys, json, tempfile, subprocess as sp

E = Path('/mnt/e/TB371FC-Repair-1219')
W = E / 'live-1221-01a2965a-w08'
P = E / 'build-01a291a2-r2'
OUT = W / 'hang-diag'
OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(P), str(W / 'handoff/ack')]
from boot_read import parse, cpio, sha
from boot_pack import repack, unpack, gzip9, ungz
import elf64 as elf

base = W / 'w02/boot-K2-W02-e3380fad.img'
orig = base.read_bytes()
assert sha(orig) == 'e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7'
obj = parse(orig)
old_rd = ungz(obj['ramdisk'])
assert repack(old_rd, {}) == old_rd

items = {a: v for a, f, v, *_ in cpio(old_rd)}
order = items['lib/modules/modules.load'].decode().splitlines()
assert len(order) == 106

first = ['tb371fc-ktz8866.ko', 'panel-novatek-nt36523.ko', 'nt36523_ts.ko']
last = ['pci-pwrctrl-pwrseq.ko', 'mhi.ko', 'qrtr-mhi.ko', 'ath11k.ko', 'ath11k_pci.ko', 'hci_uart.ko']
assert all(x in order for x in first + last)
mid = [x for x in order if x not in first and x not in last]
new_order = first + mid + last
assert len(new_order) == 106 and set(new_order) == set(order)

# Verify module dependency order is satisfied for all 106 boot modules
with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    seen = set()
    for fname in new_order:
        b = items['lib/modules/' + fname]
        fp = t / fname
        fp.write_bytes(b)
        sec = elf.sections(fp)
        meta = elf.modinfo(sec)
        modname = [m[5:] for m in meta if m.startswith('name=')][0] if any(m.startswith('name=') for m in meta) else fname[:-3].replace('-', '_')
        deps = [z.replace('-', '_') for m in meta if m.startswith('depends=') for z in m[8:].split(',') if z]
        missing = set(deps) - seen
        assert not missing, f'{fname} missing earlier deps: {missing}'
        seen.add(modname.replace('-', '_'))
    print('DEP_ORDER_OK 106/106')
    print('FIRST_5:', new_order[:5])
    print('LAST_8:', new_order[-8:])

    new_load = ('\n'.join(new_order) + '\n').encode()
    # Same exact newc reconstruction as boot_pack.repack, allowing non-ELF modules.load
    import stat
    out_cpio = bytearray(); replaced = False
    for name, fields, payload, i, start, end in cpio(old_rd):
        if name == 'lib/modules/modules.load':
            assert stat.S_ISREG(fields[1]) and fields[4] == 1
            payload = new_load
            fields[6] = len(payload)
            replaced = True
        header = old_rd[i:i+110]
        fmt = '%08x' if header != header.upper() else '%08X'
        out_cpio += b'070701' + ''.join(fmt % x for x in fields).encode()
        out_cpio += name.encode() + b'\0'; out_cpio += b'\0' * (-len(out_cpio) % 4)
        out_cpio += payload; out_cpio += b'\0' * (-len(out_cpio) % 4)
    assert replaced
    out_cpio += b'\0' * (-len(out_cpio) % 512)
    raw = bytes(out_cpio)
    assert len(list(cpio(raw))) == len(list(cpio(old_rd)))
    enc = gzip9(raw)
    assert ungz(enc) == raw

    opts = unpack(base, t / 'orig')
    ci = opts.index('--cmdline')
    cmd = opts[ci + 1]
    assert 'console=tty0' in cmd, f'missing console=tty0 in {cmd}'
    assert len(cmd) + len(' ignore_loglevel') < 1500
    opts_r = opts.copy()
    rd_p = t / 'reorder.ramdisk'
    rd_p.write_bytes(enc)
    opts_r[opts_r.index('--ramdisk') + 1] = str(rd_p)
    opts_r[ci + 1] = cmd + ' ignore_loglevel'

    # Empty round-trip check
    empty_out = t / 'empty.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts, '-o', empty_out], check=True)
    assert empty_out.read_bytes() == orig, 'empty round-trip mismatch!'

    # Pack reorder image
    re_out = t / 'reorder.img'
    sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *opts_r, '-o', re_out], check=True)
    bs = re_out.read_bytes()
    h = sha(bs)
    pobj = parse(bs)
    assert pobj['kernel'] == obj['kernel'] and pobj['dtb'] == obj['dtb']
    out_img = OUT / f'boot-W02-REORDER-{h[:8]}.img'
    out_img.write_bytes(bs)
    (OUT / 'boot-W02-REORDER.json').write_text(json.dumps(dict(
        file=out_img.name, bytes=len(bs), sha256=h, base=sha(orig),
        first=first, last=last, added_cmdline='ignore_loglevel',
        kernel_unchanged=True, dtb_unchanged=True, modules_count=106,
    ), indent=2) + '\n')
    print('REORDER_PACK_OK', out_img.name, len(bs), h)
