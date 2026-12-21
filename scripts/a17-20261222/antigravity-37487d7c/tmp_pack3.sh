python3 - <<'PY'
import sys, tempfile, shutil, subprocess as sp
from pathlib import Path
sys.path[:0] = ['/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2', '/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/handoff/ack']
from boot_read import sha
from boot_pack import unpack

OUT = Path('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag')
base = OUT / 'boot-W09-BISECT-37827706.img'
mk = Path('/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2/host/mkbootimg.py')

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    cl_idx = opts.index('--cmdline') + 1
    dtb_idx = opts.index('--dtb') + 1
    base_cl = opts[cl_idx]
    base_dtb = Path(opts[dtb_idx])

    for name, add_cl, drop_coh in [
        ('PERF', ' cpufreq.default_governor=performance', False),
        ('MAXCPU4', ' maxcpus=4', False),
        ('NOCOHERENT', '', True),
    ]:
        o = list(opts)
        new_cl = base_cl + add_cl
        assert len(new_cl) <= 511, f'{name} cmdline too long: {len(new_cl)}'
        o[cl_idx] = new_cl
        if drop_coh:
            nd = t / f'{name}.dtb'
            shutil.copy2(base_dtb, nd)
            # Check fdtput exists
            if shutil.which('fdtput'):
                sp.run(['fdtput', '-d', str(nd), '/soc@0/iommu@15000000', 'dma-coherent'], check=True)
                o[dtb_idx] = str(nd)
                # verify deleted
                r = sp.run(['fdtget', str(nd), '/soc@0/iommu@15000000', 'dma-coherent'], capture_output=True, text=True)
                print(name, 'fdtget dma-coherent rc=', r.returncode)
            else:
                print(name, 'SKIP: no fdtput')
                continue
        op = t / f'{name}.img'
        sp.run([sys.executable, '-B', str(mk), *o, '-o', str(op)], check=True)
        bs = op.read_bytes()
        h = sha(bs)
        fn = f'boot-W09B-{name}-{h[:8]}.img'
        (OUT / fn).write_bytes(bs)
        print('PACKED', fn, len(bs), h, 'cmdlen=', len(new_cl))
PY