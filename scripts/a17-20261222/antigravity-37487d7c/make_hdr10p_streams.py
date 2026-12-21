"""Extract Annex-B HEVC from pq1000.mp4 and generate paired stripped + ST 2094-40 HDR10+ streams."""
import json
import struct
from pathlib import Path

SRC = Path(r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work\scan\media\pq1000.mp4')
OUT = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\hdr10p_test')
OUT.mkdir(parents=True, exist_ok=True)

class BitWriter:
    def __init__(self):
        self.bits = []
    def u(self, n, val):
        for i in range(n - 1, -1, -1):
            self.bits.append((val >> i) & 1)
    def finish_bytes(self):
        while len(self.bits) % 8 != 0:
            self.bits.append(0)
        out = bytearray()
        for i in range(0, len(self.bits), 8):
            b = 0
            for j in range(8):
                b = (b << 1) | self.bits[i + j]
            out.append(b)
        return bytes(out)

def encode_st2094_40(target_nits, maxscl_nits, avg_nits, dist_pcts, knee_x, knee_y, anchors):
    """Build spec-compliant SMPTE ST 2094-40 itu_t_t35 payload starting at 0xB5."""
    bw = BitWriter()
    bw.u(8, 0xB5)      # country_code: USA
    bw.u(16, 0x003C)   # provider_code: Samsung
    bw.u(16, 0x0001)   # provider_oriented_code: ST 2094-40
    bw.u(8, 0x04)      # application_identifier
    bw.u(8, 0x01)      # application_version
    bw.u(2, 1)         # num_windows = 1
    bw.u(27, target_nits)
    bw.u(1, 0)         # targeted_system_display_actual_peak_luminance_flag
    for v in maxscl_nits:
        bw.u(17, min(100000, max(0, v * 10)))
    bw.u(17, min(100000, max(0, avg_nits * 10)))
    bw.u(4, len(dist_pcts))
    for idx, val_nits in dist_pcts:
        bw.u(7, idx)
        bw.u(17, min(100000, max(0, val_nits * 10)))
    bw.u(10, 0)        # fraction_bright_pixels
    bw.u(1, 0)         # mastering_display_actual_peak_luminance_flag
    bw.u(1, 1)         # tone_mapping_flag
    bw.u(12, knee_x)
    bw.u(12, knee_y)
    bw.u(4, len(anchors))
    for a in anchors:
        bw.u(10, a)
    bw.u(1, 0)         # color_saturation_mapping_flag
    return bw.finish_bytes()

def add_emulation_prevention(rbsp: bytes) -> bytes:
    out = bytearray()
    zeros = 0
    for b in rbsp:
        if zeros >= 2 and b <= 3:
            out.append(0x03)
            zeros = 0
        out.append(b)
        zeros = zeros + 1 if b == 0 else 0
    return bytes(out)

def make_hevc_prefix_sei_t35(t35: bytes) -> bytes:
    rbsp = bytearray()
    rbsp.append(4)  # payloadType = user_data_registered_itu_t_t35
    sz = len(t35)
    while sz >= 255:
        rbsp.append(255)
        sz -= 255
    rbsp.append(sz)
    rbsp.extend(t35)
    rbsp.append(0x80)  # rbsp_trailing_bits
    # HEVC PREFIX_SEI_NUT (type 39): (39 << 1) = 0x4E, nuh_layer_id=0, nuh_temporal_id_plus1=1 -> 0x01
    return b'\x00\x00\x00\x01\x4e\x01' + add_emulation_prevention(bytes(rbsp))

def parse_boxes(data, start, end):
    pos = start
    while pos + 8 <= end:
        size, btype = struct.unpack_from('>I4s', data, pos)
        hdr = 8
        if size == 1:
            size = struct.unpack_from('>Q', data, pos + 8)[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        yield btype, pos + hdr, pos + size
        pos += size

def find_path(data, start, end, path):
    for btype, s, e in parse_boxes(data, start, end):
        if btype == path[0]:
            if len(path) == 1:
                return s, e
            res = find_path(data, s, e, path[1:])
            if res:
                return res
    return None

def extract_hevc(mp4_path: Path):
    data = mp4_path.read_bytes()
    moov = find_path(data, 0, len(data), [b'moov'])
    assert moov
    # Find video trak (the one containing hvc1/hev1)
    hvcc = None
    stbl = None
    for btype, s, e in parse_boxes(data, moov[0], moov[1]):
        if btype != b'trak':
            continue
        sb = find_path(data, s, e, [b'mdia', b'minf', b'stbl'])
        if not sb:
            continue
        stsd = find_path(data, sb[0], sb[1], [b'stsd'])
        if not stsd:
            continue
        for stype, ss, se in parse_boxes(data, stsd[0] + 8, stsd[1]):
            if stype in (b'hvc1', b'hev1'):
                h = find_path(data, ss + 78, se, [b'hvcC'])
                if h:
                    hvcc = data[h[0]:h[1]]
                    stbl = sb
                    w, hh = struct.unpack_from('>HH', data, ss + 24)
                    break
        if hvcc:
            break
    assert hvcc and stbl, 'No hvcC track found'
    # Parse hvcC
    nal_len_size = (hvcc[21] & 3) + 1
    num_arrays = hvcc[22]
    pos = 23
    csd_nals = []
    for _ in range(num_arrays):
        atype = hvcc[pos] & 0x3f
        cnt = struct.unpack_from('>H', hvcc, pos + 1)[0]
        pos += 3
        for _ in range(cnt):
            nlen = struct.unpack_from('>H', hvcc, pos)[0]
            pos += 2
            csd_nals.append(hvcc[pos:pos + nlen])
            pos += nlen
    # Parse stsz, stco/co64, stsc
    stsz_b = find_path(data, stbl[0], stbl[1], [b'stsz'])
    sample_size, sample_count = struct.unpack_from('>II', data, stsz_b[0] + 4)
    sizes = ([sample_size] * sample_count if sample_size else
             list(struct.unpack_from(f'>{sample_count}I', data, stsz_b[0] + 12)))
    stco_b = find_path(data, stbl[0], stbl[1], [b'stco'])
    if stco_b:
        ccnt = struct.unpack_from('>I', data, stco_b[0] + 4)[0]
        offsets = list(struct.unpack_from(f'>{ccnt}I', data, stco_b[0] + 8))
    else:
        co64_b = find_path(data, stbl[0], stbl[1], [b'co64'])
        ccnt = struct.unpack_from('>I', data, co64_b[0] + 4)[0]
        offsets = list(struct.unpack_from(f'>{ccnt}Q', data, co64_b[0] + 8))
    stsc_b = find_path(data, stbl[0], stbl[1], [b'stsc'])
    ecnt = struct.unpack_from('>I', data, stsc_b[0] + 4)[0]
    entries = [struct.unpack_from('>III', data, stsc_b[0] + 8 + i * 12) for i in range(ecnt)]
    samples = []
    si = 0
    for ci, off in enumerate(offsets):
        cnum = ci + 1
        spc = entries[0][1]
        for fc, spc_e, _ in entries:
            if cnum >= fc:
                spc = spc_e
        cur = off
        for _ in range(spc):
            if si >= sample_count:
                break
            sz = sizes[si]
            sdata = data[cur:cur + sz]
            cur += sz
            si += 1
            nals = []
            p = 0
            while p + nal_len_size <= len(sdata):
                nl = int.from_bytes(sdata[p:p + nal_len_size], 'big')
                p += nal_len_size
                nals.append(sdata[p:p + nl])
                p += nl
            samples.append(nals)
    return w, hh, csd_nals, samples

w, h, csd_nals, samples = extract_hevc(SRC)
# Limit to first 12 frames (or all if fewer) for crisp deterministic verification
use_n = min(len(samples), 12)
pcts_a = [(1, 10), (5, 30), (10, 60), (25, 120), (50, 240), (75, 420), (90, 650), (95, 780), (99, 800)]
pcts_b = [(1, 20), (5, 80), (10, 200), (25, 500), (50, 1000), (75, 2200), (90, 3200), (95, 3800), (99, 4000)]
scene_a = encode_st2094_40(
    target_nits=420,
    maxscl_nits=(800, 750, 700),
    avg_nits=220,
    dist_pcts=pcts_a,
    knee_x=2048, knee_y=2800,
    anchors=[120, 260, 410, 560, 700, 820, 910, 970, 1005],
)
scene_b = encode_st2094_40(
    target_nits=420,
    maxscl_nits=(4000, 3900, 3800),
    avg_nits=900,
    dist_pcts=pcts_b,
    knee_x=800, knee_y=1200,
    anchors=[60, 140, 250, 390, 540, 690, 820, 920, 990],
)

stripped = bytearray()
dynamic = bytearray()
for n in csd_nals:
    stripped.extend(b'\x00\x00\x00\x01' + n)
    dynamic.extend(b'\x00\x00\x00\x01' + n)

expected = []
for i in range(use_n):
    # First half: Scene A, second half: Scene B, last 2 frames: no SEI (verify sticky clear!)
    if i < max(1, use_n // 3):
        t35 = scene_a
        label = 'sceneA'
    elif i < max(2, (2 * use_n) // 3):
        t35 = scene_b
        label = 'sceneB'
    else:
        t35 = None
        label = 'none'
    expected.append({'frame': i, 'label': label, 'hex': t35.hex() if t35 else None, 'len': len(t35) if t35 else 0})
    nals = samples[i]
    # Insert prefix SEI right before first VCL NAL (type < 32)
    inserted = False
    for n in nals:
        nt = (n[0] >> 1) & 0x3f
        stripped.extend(b'\x00\x00\x00\x01' + n)
        if not inserted and nt < 32 and t35 is not None:
            dynamic.extend(make_hevc_prefix_sei_t35(t35))
            inserted = True
        dynamic.extend(b'\x00\x00\x00\x01' + n)

(OUT / 'hdr10p_stripped.hevc').write_bytes(stripped)
(OUT / 'hdr10p_dynamic.hevc').write_bytes(dynamic)
(OUT / 'expected.json').write_text(json.dumps({
    'source': str(SRC), 'width': w, 'height': h,
    'total_samples': len(samples), 'used_frames': use_n,
    'sceneA_hex': scene_a.hex(), 'sceneB_hex': scene_b.hex(),
    'frames': expected,
}, indent=2), encoding='utf8')
print(f'HDR10P_STREAMS_OK {w}x{h} frames={use_n}/{len(samples)} stripped={len(stripped)} dynamic={len(dynamic)}')
print(f'sceneA({len(scene_a)}B)={scene_a.hex()[:48]}...')
print(f'sceneB({len(scene_b)}B)={scene_b.hex()[:48]}...')
