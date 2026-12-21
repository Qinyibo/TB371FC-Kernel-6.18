"""Verify K1 (AB30-DITHER) or K2 (AB30-DITHER-GC) live on TB371FC."""
import sys, re, json, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import verify_live, ROOT, PROOF, W, VKL, VK3, log, write, check, root, sh, js
import scanlive, live
from live import INST, VIDEO, absent

def main():
    boot_label, vendor_label, runid, *seq = sys.argv[1:]
    d = verify_live(boot_label, vendor_label)
    t = d.u
    check(absent(t, VIDEO) and absent(t, INST), 'test pkg present')
    # Check dmesg for display errors / underflow / smmu
    err = root(t, 'dmesg | grep -iE "underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip" || true')
    log('dmesg display errs:', err[:500] if err else 'NONE')

    # Probe crtc-0 CRC sources (lm and encoder) while screen is on via screen()
    crc_res = {}
    live.BASE = {'gate': d.gate()}
    rec = {'boot': boot_label, 'vendor': vendor_label, 'runs': [], 'start': time.time()}
    with live.screen(d, rec):
        time.sleep(0.5)
        for src in ('lm', 'encoder'):
            try:
                root(t, f'echo {src} > /sys/kernel/debug/dri/0/crtc-0/crc/control')
                out = root(t, 'head -n 4 /sys/kernel/debug/dri/0/crtc-0/crc/data', 10)
                crc_res[src] = out.splitlines()
            except Exception as e:
                crc_res[src] = [f'ERR: {e}']
            finally:
                try: root(t, 'echo none > /sys/kernel/debug/dri/0/crtc-0/crc/control')
                except Exception: pass
        # Also dump DSI-1 output_bpc and state when active
        bpc = root(t, 'cat /sys/kernel/debug/dri/0/DSI-1/output_bpc')
        state = root(t, 'grep -E "^(plane|crtc|connector)\\[|format=|active=|mode: |lm\\[|dspp\\[|ctl\\[" /sys/kernel/debug/dri/0/state | cut -c1-110')
    print('OUTPUT_BPC:', bpc)
    print('CRC:', json.dumps(crc_res, indent=2))
    print('ACTIVE_STATE:', state[:1200])

    # Run finalscan synthetic + video sequence
    scanlive.OUT = PROOF
    live.OUT = PROOF
    before = set(PROOF.glob('finalscan-*.json'))
    scanlive.run_window('finalscan', ['b' + s for s in seq])
    p, = set(PROOF.glob('finalscan-*.json')) - before
    data = js(p)
    summary = []
    for r in data['runs']:
        planes = [s for s in r['lines'] if s.startswith('PLANE id=')]
        check('KMS_END result=0' in r['lines'] and len(planes) == 8, 'KMS inventory')
        summary.append(dict(
            code=r['code'],
            ab30=sum('AB30=1' in x for x in planes),
            gamma=[s for s in r['lines'] if 'key=GAMMA_LUT' in s],
            kms=[s.strip().split()[0][7:] for s in r['scanout'] if 'format=' in s],
            output=[s for s in r['sf'] if 'hdrOutputType' in s],
            mode=[s.strip() for s in r['scanout'] if '2944x1840' in s and 'mode:' in s],
            crtc_props=[s for s in r['lines'] if 'KMS id=93 ' in s],
        ))
    out_json = PROOF / (runid + '.json')
    write(out_json, dict(boot=boot_label, vendor=vendor_label, file=p.name, dmesgErrors=err, outputBpc=bpc, crc=crc_res, rows=summary))
    print('RESULT', [(r['code'], r['ab30'], r['kms'], r['gamma']) for r in summary])
    print('CRTC93_PROPS', summary[0]['crtc_props'])

    # Post-scan dmesg check
    err2 = root(t, 'dmesg | grep -iE "underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip" || true')
    print('POST_DMESG_ERRS:', err2 if err2 else 'NONE')

if __name__ == '__main__':
    main()
