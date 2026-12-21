"""Run Hdr10pSfTest across stripped, sceneA_only, sceneB_only, and dynamic; quantify AB30 & FP16 diffs."""
import json
import re
import sys
import time
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh, adb

CAP_RE = re.compile(
    r'CAP clip=(\S+) cap=(\d+) frame=(\d+) ts=(\d+) space=(\d+) '
    r'mean=([0-9.]+),([0-9.]+),([0-9.]+) min=([0-9.]+) p50=([0-9.]+) p95=([0-9.]+) max=([0-9.]+) '
    r'desc=(\d+) r=([0-9.,]+)'
)
OUT_RE = re.compile(r'OUT frame=(\d+) pts=(\d+) h10p=(\S+)')
DONE_RE = re.compile(
    r'DONE clip=(\S+) fmt=(\d+) frames=(\d+) caps=(\d+) elapsedMs=(\d+) '
    r'avgFrameMs=([0-9.]+) minMs=(\d+) maxMs=(\d+)'
)

def run_clip(t, clip, fmt='1010102', pace_ms=180, loops=1):
    sh(t, 'logcat -c')
    cmd = (
        f'am instrument -w -e clip {clip} -e fmt {fmt} -e paceMs {pace_ms} -e loops {loops} '
        'org.example.hdr10ptest/.Hdr10pInstr'
    )
    inst_out = sh(t, cmd, 90)
    logs = sh(t, 'logcat -d -s Hdr10pSf:I')
    caps = []
    outs = []
    done = None
    for line in logs.splitlines():
        if m := CAP_RE.search(line):
            vals = [float(x) for x in m.group(14).split(',')]
            caps.append(dict(
                clip=m.group(1), cap=int(m.group(2)), frame=int(m.group(3)),
                ts=int(m.group(4)), space=int(m.group(5)),
                mean=[float(m.group(6)), float(m.group(7)), float(m.group(8))],
                min=float(m.group(9)), p50=float(m.group(10)), p95=float(m.group(11)),
                max=float(m.group(12)), desc=int(m.group(13)), r=vals,
            ))
        elif m := OUT_RE.search(line):
            outs.append(dict(frame=int(m.group(1)), pts=int(m.group(2)), h10p=m.group(3)))
        elif m := DONE_RE.search(line):
            done = dict(
                clip=m.group(1), fmt=int(m.group(2)), frames=int(m.group(3)),
                caps=int(m.group(4)), elapsedMs=int(m.group(5)),
                avgFrameMs=float(m.group(6)), minMs=int(m.group(7)), maxMs=int(m.group(8)),
            )
    return dict(clip=clip, fmt=fmt, paceMs=pace_ms, loops=loops, inst=inst_out.strip(), done=done, outs=outs, caps=caps, raw_tail=logs.splitlines()[-10:])

def diff_rows(a, b):
    assert len(a) == len(b)
    diffs = [abs(x - y) for x, y in zip(a, b)]
    s = sorted(diffs)
    return dict(
        mad=round(sum(diffs) / len(diffs), 5),
        p95=round(s[int(len(s) * 0.95)], 5),
        max=round(s[-1], 5),
    )

def pick_frame(run, target_frame):
    # Choose the last captured image for target_frame (after composition settled)
    matches = [c for c in run['caps'] if c['frame'] == target_frame]
    return matches[-1] if matches else None

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    d = Pair()
    t = d.u
    apk = SCRATCH / 'hdr10p-sf-test.apk'
    if mode in ('install', 'all'):
        print('Installing', apk.name)
        print(sh(t, 'pm uninstall org.example.hdr10ptest || true'))
        adb('-t', t, 'install', '-t', '-r', str(apk), timeout=40)
    results = {}
    tomb_before = root(t, 'ls -t /data/tombstones')
    for fmt in ['1010102', '8888']:
        results[fmt] = {}
        for clip in ['stripped', 'sceneA_only', 'sceneB_only', 'dynamic']:
            r = run_clip(t, clip, fmt=fmt, pace_ms=200, loops=1)
            results[fmt][clip] = r
            print(f'[{fmt}/{clip}] done={r["done"]} caps={len(r["caps"])} outs={len(r["outs"])}')
            for c in r['caps']:
                print(f'  frame={c["frame"]:2d} meanR={c["mean"][0]:.4f} p50={c["p50"]:.4f} p95={c["p95"]:.4f} max={c["max"]:.4f} desc={c["desc"]}')
        # Compare representative mid-stream frame (e.g. frame 5 or common frame)
        st = pick_frame(results[fmt]['stripped'], 5) or (results[fmt]['stripped']['caps'][-1] if results[fmt]['stripped']['caps'] else None)
        sa = pick_frame(results[fmt]['sceneA_only'], 5) or (results[fmt]['sceneA_only']['caps'][-1] if results[fmt]['sceneA_only']['caps'] else None)
        sb = pick_frame(results[fmt]['sceneB_only'], 5) or (results[fmt]['sceneB_only']['caps'][-1] if results[fmt]['sceneB_only']['caps'] else None)
        if st and sa and sb:
            print(f'=== DIFFS fmt={fmt} ===')
            print('  A vs B:', diff_rows(sa['r'], sb['r']))
            print('  A vs stripped:', diff_rows(sa['r'], st['r']))
            print('  B vs stripped:', diff_rows(sb['r'], st['r']))
            results[fmt]['diffs'] = dict(
                A_vs_B=diff_rows(sa['r'], sb['r']),
                A_vs_stripped=diff_rows(sa['r'], st['r']),
                B_vs_stripped=diff_rows(sb['r'], st['r']),
            )
    # 30 fps pacing stress check (60 frames = 5 loops x 12 frames)
    perf = run_clip(t, 'dynamic', fmt='1010102', pace_ms=33, loops=5)
    results['perf_30fps'] = perf
    print('[perf_30fps]', perf['done'])
    tomb_after = root(t, 'ls -t /data/tombstones')
    results['tombstones_unchanged'] = (tomb_before == tomb_after)
    print('TOMBSTONES_UNCHANGED:', results['tombstones_unchanged'])
    out_file = Path(sys.argv[2]) if len(sys.argv) > 2 else (SCRATCH / 'hdr10p_sf_results.json')
    out_file.write_text(json.dumps(results, indent=2), encoding='utf8')
    print('SAVED', out_file)

if __name__ == '__main__':
    main()
