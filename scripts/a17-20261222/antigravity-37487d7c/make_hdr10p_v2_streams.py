"""Generate realistic monotonic ST 2094-40 HDR10+ paired test streams for live SurfaceFlinger FP16/AB30 verification."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_hdr10p_streams import encode_st2094_40, make_hevc_prefix_sei_t35, extract_hevc, SRC

OUT = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\hdr10p_test_v2')
OUT.mkdir(parents=True, exist_ok=True)

w, h, csd_nals, samples = extract_hevc(SRC)
use_n = min(len(samples), 12)

# Scene A: moderate peak (800 nits), lifted knee/midtones
pcts_a = [(1, 10), (5, 30), (10, 60), (25, 130), (50, 260), (75, 450), (90, 650), (95, 760), (99, 800)]
scene_a = encode_st2094_40(
    target_nits=420,
    maxscl_nits=(800, 750, 700),
    avg_nits=220,
    dist_pcts=pcts_a,
    knee_x=1433, knee_y=2100,
    anchors=[600, 700, 790, 860, 915, 955, 980, 998, 1015],
)

# Scene B: bright peak (4000 nits), aggressive highlight compression
pcts_b = [(1, 20), (5, 80), (10, 200), (25, 500), (50, 1000), (75, 2200), (90, 3200), (95, 3800), (99, 4000)]
scene_b = encode_st2094_40(
    target_nits=420,
    maxscl_nits=(4000, 3900, 3800),
    avg_nits=900,
    dist_pcts=pcts_b,
    knee_x=820, knee_y=1150,
    anchors=[360, 470, 580, 680, 770, 850, 915, 965, 1005],
)

# Save full-stream single-scene variants AND dynamic switching variant so SurfaceFlinger readback can compare cleanly!
variants = {
    'stripped': lambda i: None,
    'sceneA_only': lambda i: scene_a,
    'sceneB_only': lambda i: scene_b,
    'dynamic': lambda i: scene_a if i < 4 else (scene_b if i < 8 else None),
}

summary = {'width': w, 'height': h, 'used_frames': use_n, 'sceneA_hex': scene_a.hex(), 'sceneB_hex': scene_b.hex(), 'files': {}}
for name, fn in variants.items():
    buf = bytearray()
    for n in csd_nals[:3]:
        buf.extend(b'\x00\x00\x00\x01' + n)
    for i in range(use_n):
        t35 = fn(i)
        inserted = False
        for n in samples[i]:
            nt = (n[0] >> 1) & 0x3f
            if not inserted and nt < 32 and t35 is not None:
                buf.extend(make_hevc_prefix_sei_t35(t35))
                inserted = True
            buf.extend(b'\x00\x00\x00\x01' + n)
    fp = OUT / f'hdr10p_v2_{name}.hevc'
    fp.write_bytes(buf)
    summary['files'][name] = {'path': str(fp), 'size': len(buf)}

(OUT / 'manifest.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
print('V2_STREAMS_OK', json.dumps(summary['files']))
