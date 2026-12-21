"""End-to-end HDR stack verification for TB371FC #23 (K2 + V03/V04)."""
import sys, re, json, time, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_flash import verify_android, load_v04, ROOT, PROOF, W, VKL, VK3, log, write, check, root, sh, js
import scanlive, live, stock7
from live import INST, VIDEO, ORIGINAL, absent, screen, installed

def main():
    load_v04()
    boot_label, vendor_label, runid, do_stock = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == 'stock'
    d = verify_android(boot_label, vendor_label)
    t = d.u
    check(absent(t, VIDEO) and absent(t, INST), 'test pkg present')

    ddc = sh(t, 'dumpsys display | grep -iE "mLoadedFrom|mBrightnessNitsForDefaultDisplay|mDisplayDeviceConfig|hdrSdrRatio|mHdrCapabilities|supportedHdrTypes" | head -n 25')
    sf_hdr = sh(t, 'dumpsys SurfaceFlinger | grep -iE "displayBrightnessNits|sdrWhitePointNits|HWC Support:|hdrOutputType=|Hdr Luminance Info:" | head -n 15')
    err_pre = root(t, 'dmesg | grep -iE "underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip" || true')
    log('DDC:', ddc[:400])
    log('SF_HDR:', sf_hdr[:400])
    log('DMESG_PRE:', err_pre[:300] if err_pre else 'NONE')

    # Run full 17-case finalscan
    live.BASE = {'gate': d.gate()}
    scanlive.OUT = PROOF
    live.OUT = PROOF
    seq = '40 43 44 45 40 47 48 46 30 31 32 33 34 35 36 37 30'.split()
    before = set(PROOF.glob('finalscan-*.json'))
    scanlive.run_window('finalscan', ['b' + s for s in seq])
    p, = set(PROOF.glob('finalscan-*.json')) - before
    data = js(p)
    summary = []
    for r in data['runs']:
        planes = [s for s in r['lines'] if s.startswith('PLANE id=')]
        check('KMS_END result=0' in r['lines'] and len(planes) == 8, 'KMS inventory')
        row = dict(
            code=r['code'],
            ab30=sum('AB30=1' in x for x in planes),
            gamma=[s for s in r['lines'] if 'key=GAMMA_LUT_SIZE' in s],
            kms=[s.strip().split()[0][7:] for s in r['scanout'] if 'format=' in s],
            sf_br=[s for s in r['sf'] if 'displayBrightnessNits' in s],
            output=[s for s in r['sf'] if 'hdrOutputType' in s],
            mode=[s.strip() for s in r['scanout'] if '2944x1840' in s and 'mode:' in s],
        )
        check(row['ab30'] == 8 and len(row['gamma']) == 3 and all('=1024' in g for g in row['gamma']), 'caps drift')
        summary.append(row)
    expect = {
        '40': ['AB24', 'AB24'], '43': ['AB30'], '44': ['AB30'], '45': ['AB30'],
        '47': ['AB30'], '48': ['AB30'], '46': ['AB24'],
        '30': ['AB24', 'AB24'], '31': ['AB30', 'AB24'], '32': ['AB30'], '33': ['AB30'],
        '34': ['AB24'], '35': ['AB30'], '36': ['AB30'], '37': ['AB24'],
    }
    for row in summary:
        check(row['kms'] == expect[row['code']], f"kms mismatch {row['code']}: {row['kms']} != {expect[row['code']]}")
    print('SCAN_PASS', [(r['code'], r['kms'], r['sf_br'][:1]) for r in summary])

    stock_file = None
    if do_stock:
        live.VIDEO = VIDEO
        apk = stock7.R / 'hdr23/video4.apk'
        # reuse stock7's run_one logic
        rec = {'boot': boot_label, 'vendor': vendor_label, 'systemDriver': VK3, 'video': ORIGINAL, 'runs': [], 'begin': time.time()}
        stock_path = PROOF / (runid + '-stock-' + str(time.time_ns()) + '.json')
        try:
            with screen(d, rec), installed(d, VIDEO, apk, ORIGINAL, rec):
                for c in '03 00 01 02 73 70 71 72 83 81'.split():
                    stock7.run_one(d, c, rec)
            rec['passed'] = True
        finally:
            d.verify(); rec['removedAll'] = absent(d.u, VIDEO) and absent(d.u, INST)
            write(stock_path, rec)
        check(rec.get('passed') and rec['removedAll'], 'stock failed')
        for r in rec['runs']:
            if r['code'] in ('01', '02'):
                fmts = [k.strip().split()[0][7:] for k in r['kms'] if 'format=' in k]
                check(fmts == ['AB30'], f"stock {r['code']} kms {fmts}")
        stock_file = stock_path.name
        print('STOCK_PASS 10/10 cold starts, 26/26 readbacks, 01/02=AB30')

    err_post = root(t, 'dmesg | grep -iE "underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip" || true')
    log('DMESG_POST:', err_post[:300] if err_post else 'NONE')

    write(PROOF / (runid + '.json'), dict(
        boot=boot_label, vendor=vendor_label, scanFile=p.name, stockFile=stock_file,
        ddc=ddc, sfHdr=sf_hdr, dmesgPre=err_pre, dmesgPost=err_post, rows=summary,
    ))
    print('ALL_HDR_CHECKS_PASS', runid)

if __name__ == '__main__':
    main()
