DTC=/root/ack-net.A9YKhA/build/out/scripts/dtc/dtc
test -x "$DTC" || DTC=$(which dtc || true)
echo "DTC=$DTC"
python3 - "$DTC" <<'PY'
import sys, tempfile, subprocess as sp
from pathlib import Path
sys.path[:0] = ['/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2', '/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/handoff/ack']
from boot_read import sha
from boot_pack import unpack

dtc = sys.argv[1]
OUT = Path('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag')
base = OUT / 'boot-W09-BISECT-37827706.img'
mk = Path('/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2/host/mkbootimg.py')

with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    t = Path(td)
    opts = unpack(base, t / 'orig')
    dtb_idx = opts.index('--dtb') + 1
    dts_p = t / 'base.dts'
    if dtc:
        sp.run([dtc, '-I', 'dtb', '-O', 'dts', '-o', str(dts_p), opts[dtb_idx]], check=True)
        txt = dts_p.read_text()
        print('=== CHECK NODES IN ACTUAL BOOT DTB ===')
        for marker in ['iommu@15000000 {', 'ufshc@1d84000 {', 'pcie@1c00000 {', 'high-memory-guard@1d3000000 {', 'system-cache-controller@', 'cpufreq@18591000 {']:
            idx = txt.find(marker)
            if idx != -1:
                block = txt[idx:idx+900]
                end = block.find('\n\t\t};')
                print(f'--- {marker} ---')
                print(block[:min(len(block), end+5 if end!=-1 else 600)])
        # Build NOCOHERENT dtb by deleting dma-coherent inside iommu@15000000
        idx = txt.find('iommu@15000000 {')
        assert idx != -1
        end = txt.find('};', idx)
        blk = txt[idx:end]
        assert '\t\t\tdma-coherent;\n' in blk, repr(blk[-200:])
        new_blk = blk.replace('\t\t\tdma-coherent;\n', '', 1)
        ndts = t / 'nocoh.dts'
        ndts.write_text(txt[:idx] + new_blk + txt[end:])
        ndtb = t / 'nocoh.dtb'
        sp.run([dtc, '-I', 'dts', '-O', 'dtb', '-o', str(ndtb), str(ndts)], check=True)
        # Verify removed
        chk = sp.run([dtc, '-I', 'dtb', '-O', 'dts', str(ndtb)], capture_output=True, text=True, check=True).stdout
        ci = chk.find('iommu@15000000 {'); ce = chk.find('};', ci)
        assert 'dma-coherent' not in chk[ci:ce]
        o = list(opts); o[dtb_idx] = str(ndtb)
        op = t / 'nocoh.img'
        sp.run([sys.executable, '-B', str(mk), *o, '-o', str(op)], check=True)
        bs = op.read_bytes(); h = sha(bs)
        fn = f'boot-W09B-NOCOHERENT-{h[:8]}.img'
        (OUT / fn).write_bytes(bs)
        print('PACKED', fn, len(bs), h)
        # Also pack NOPCIE (initcall_blacklist=qcom_pcie_driver_init)
        cl_idx = opts.index('--cmdline') + 1
        cl2 = opts[cl_idx] + ' initcall_blacklist=qcom_pcie_driver_init'
        print('NOPCIE cmdlen=', len(cl2))
        if len(cl2) <= 511:
            o2 = list(opts); o2[cl_idx] = cl2
            op2 = t / 'nopcie.img'
            sp.run([sys.executable, '-B', str(mk), *o2, '-o', str(op2)], check=True)
            bs2 = op2.read_bytes(); h2 = sha(bs2)
            fn2 = f'boot-W09B-NOPCIE-{h2[:8]}.img'
            (OUT / fn2).write_bytes(bs2)
            print('PACKED', fn2, len(bs2), h2)
PY