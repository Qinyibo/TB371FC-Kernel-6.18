import hashlib
import json
from pathlib import Path

BASE = Path(r'E:\TB371FC-Repair-1219')
R6 = BASE / 'live-1221-01a2965a-r6'

def check_img(label, path, exp_size, exp_sha):
    p = Path(path)
    assert p.exists(), f'MISSING {label}: {p}'
    sz = p.stat().st_size
    assert sz == exp_size, f'SIZE MISMATCH {label}: {sz} != {exp_size}'
    h = hashlib.sha256()
    with p.open('rb') as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    got = h.hexdigest()
    assert got == exp_sha, f'SHA MISMATCH {label}: {got} != {exp_sha}'
    print(f'OK {label:34s} {sz:10d} B  {got}')

checks = [
    ('boot AB30-DITHER-GC', R6 / 'ab30-dither-gc-pack/boot-ab30-dither-gc-01.img', 31666176, 'df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594'),
    ('vendor V04', R6 / 'vendor-tu03-hwc02-dc/vendor-TU03-HWC02-DC-66f98e9e.img', 110546944, '66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec'),
    ('vendor V05', R6 / 'vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img', 110546944, '9a745932e10045f8502bd69c27b4cb1e12229d28dcb5ef2f52c37472375a2209'),
    ('vendor V06', R6 / 'vendor-tu03-hwc02-dc-aud01-hdr10p/vendor-TU03-HWC02-DC-AUD01-HDR10P-ad7459e1.img', 110551040, 'ad7459e181d49fbc45277ac7f1a69cea48d1dc9a8f19084cfc5d1c4ea754f54b'),
    ('vendor V06b', R6 / 'vendor-tu03-hwc02-dc-aud01-hdr10pb/vendor-TU03-HWC02-DC-AUD01-HDR10PB-02375b0d.img', 110551040, '02375b0d006337306d619b635bc8eaeefa2018d462f97afa79050ef05cd0cc5d'),
    ('vendor V07', R6 / 'vendor-tu03-hwc02-dc-aud02-hdr10pb/vendor-TU03-HWC02-DC-AUD02-HDR10PB-e39c8b71.img', 110551040, 'e39c8b713d2e6641d08a83c85d67adff8d808c52a314d4e174243b60e3dbdc64'),
    ('vendor V08 (LIVE)', R6 / 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img', 111742976, 'c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2'),
    ('system MEDIA32 (ORIG)', r'E:\TB371FC-Recovered-20261217\system_a.img', 1330266112, 'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf'),
    ('system s01 MEDIA32-HDR10P', R6 / 'system-media32-hdr10p/system-MEDIA32-HDR10P-2d2835b6.img', 1329352704, '2d2835b6e7ab115cfad0af357968c25f19329882db4e6828d4f622a3e264e37a'),
    ('system s02 MEDIA32-HDR10P2 (LIVE)', R6 / 'system-media32-hdr10p2/system-MEDIA32-HDR10P2-ec6a9bbb.img', 1329352704, 'ec6a9bbb9755619e3dc381c2dbf8bdbe5af7785f09b15775c4acd677510f2ec8'),
    ('bin surfaceflinger', R6 / 'sys-hdr10p/surfaceflinger', 10896672, 'dfe12acf88773f4d8010ad9f2793f65144e30262d3e01c335da5a3b9f5c4a332'),
    ('bin libgui.so', R6 / 'sys-hdr10p/libgui.so', 2124368, 'deaa951d94dc07e2f95dc8ca34d1ea8812236df88259d647e0512f1f68f564b8'),
    ('bin libtonemap_test', R6 / 'sys-hdr10p/libtonemap_test', 305584, 'c5def4f99dfdd8e6e46d92219a8dc9380efdfb4c4b6c277734be18dfaf115ecd'),
    ('bin libjamesdspaidl.so', R6 / 'v08-jdsp/libjamesdspaidl.so', 1872536, 'e75c1dbc44e87c48b1211c6ba1a6bb532eaf988a7acb408b44186dc4b524bf48'),
]
for args in checks:
    check_img(*args)

# Check queue.json validity and #24 / #23 state
q = json.loads((BASE / 'queue.json').read_text(encoding='utf8'))
ids = {x['id']: x for x in q}
assert len(q) == len(ids), 'duplicate queue ids'
active = [(x['id'], x['owner']) for x in q if x['state'] == 'active']
print('ACTIVE_QUEUE:', active)
for k in ('23', '24'):
    print(f'QUEUE #{k}: state={ids[k]["state"]} owner={ids[k]["owner"]!r} time={ids[k]["time"]}')

# Check receipts chain linkage
inst = R6 / 'install-01'
for prev, cur in [('v04', 'v05'), ('v05', 'v06'), ('v06', 'v06b'), ('v06b', 'v07'), ('v07', 'v08'), ('s01', 's02')]:
    rp = json.loads((inst / f'{prev}.receipt.json').read_text(encoding='utf8'))
    rc = json.loads((inst / f'{cur}.receipt.json').read_text(encoding='utf8'))
    assert rc['rollback'] == rp['hash'], f'broken chain {prev}->{cur}: {rc["rollback"]} != {rp["hash"]}'
    print(f'CHAIN_OK {prev} -> {cur}')
rs1 = json.loads((inst / 's01.receipt.json').read_text(encoding='utf8'))
assert rs1['rollback'] == 'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf'
print('CHAIN_OK MEDIA32 -> s01')
print('AUDIT_PASS1_DISK_OK')
