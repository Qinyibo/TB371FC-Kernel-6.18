import hashlib, json, os, re, pathlib, sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh, hashfile

E = pathlib.Path(r'E:\TB371FC-Repair-1219')
R = E / 'live-1221-01a2965a-r6'
I = R / 'install-01'

def chk_file(label, p, size, sha):
    assert p.exists() and not p.is_symlink(), f'missing {label}: {p}'
    assert p.stat().st_size == size, f'size {label}: {p.stat().st_size} != {size}'
    got = hashfile(p)
    assert got == sha, f'sha {label}: {got} != {sha}'
    print(f'OK FILE {label}: {size} B {got[:12]}')

print('=== 1. LOCAL IMAGES & ROLLBACK CHAIN ===')
chk_file('K2 boot_a', R / 'ab30-dither-gc-pack/boot-ab30-dither-gc-01.img', 31666176, 'df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594')
chk_file('K1 rollback', R / 'ab30-dither-pack/boot-ab30-dither-01.img', 31666176, 'c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd')
chk_file('AB30 rollback', R / 'ab30-pack/boot-ab30-01.img', 31666176, '14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252')
chk_file('V04 vendor_a', R / 'vendor-tu03-hwc02-dc/vendor-TU03-HWC02-DC-66f98e9e.img', 110546944, '66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec')
chk_file('V03 rollback', R / 'vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img', 110546944, '3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29')
chk_file('V02 vendor', R / 'vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img', 110546944, '2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519')
chk_file('TU03 vendor', R / 'vendor-tu03/vendor-TU03-67f179d5.img', 110546944, '67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba')
chk_file('MEDIA32 system_a', pathlib.Path(r'E:\TB371FC-Recovered-20261217\system_a.img'), 1330266112, 'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf')

print('\n=== 2. BASELINE.md & RECEIPTS & QUEUE ===')
bl = (E / 'BASELINE.md').read_text(encoding='utf-8-sig')
cur_headers = re.findall(r'^## 当前.*$', bl, re.M)
assert len(cur_headers) == 1, f'duplicate current headers: {cur_headers}'
for token in ('580661248', '100663296', 'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf',
              'df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594',
              '66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec',
              '3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29'):
    assert token in bl, f'missing in BASELINE.md: {token}'
print('OK BASELINE.md:', cur_headers[0])

for rec_name in ('v02.receipt.json', 'k1.receipt.json', 'k2.receipt.json', 'v03.receipt.json', 'v04.receipt.json'):
    rec = json.loads((I / rec_name).read_text(encoding='utf8'))
    assert rec['readback'] is True and rec['transport'] == 'USB + paired TLS', rec
    print('OK RECEIPT', rec_name, rec['boot'], rec['vendor'], rec['hash'][:12], rec['finished'])

v04k = json.loads((I / 'v04-kms.json').read_text(encoding='utf8'))
assert len(v04k['rows']) == 17, len(v04k['rows'])
stk = json.loads((I / v04k['stockFile']).read_text(encoding='utf8'))
assert stk['passed'] is True and stk['removedAll'] is True and len(stk['runs']) == 10
copies = 0
for r in stk['runs']:
    mags = [x for x in r['lines'] if x.startswith('MAGENTA')]
    copies += len(mags)
    for m in mags:
        assert all(q in m for q in ('status=0 kept=0 zero=0', 'opaque=8192', 'descents=0', 'total=8192')), m
    if r['code'] in ('70', '71', '72'):
        assert any('LUMA matches=64/64' in x and 'lowBitsNonzero=0' in x and 'maxDiff=0' in x for x in r['lines'])
assert copies == 26, copies
print('OK V04 EVIDENCE: 17 scan rows, 10 stock runs, 26/26 MAGENTA copies exact, 70/71/72 LUMA 64/64 exact')

q = json.loads((E / 'queue.json').read_text(encoding='utf-8-sig'))
t23 = [x for x in q if x['id'] == '23']
assert len(t23) == 1 and t23[0]['state'] == 'human' and not t23[0].get('owner'), t23
for ev in t23[0]['evidence'].split(';'):
    assert (E / ev).exists(), f'missing evidence: {ev}'
print('OK QUEUE #23:', t23[0]['state'], 'all evidence files exist')

print('\n=== 3. CHECK STALE/EMPTY FILES IN install-01 ===')
for name in ('v03-stock.json',):
    p = I / name
    if p.exists():
        print('FOUND LEFTOVER:', name, p.stat().st_size, 'B')

print('\n=== 4. LIVE DEVICE CRASH / TOMBSTONE / AVC / LEFTOVER / SERVICES ===')
d = Pair(); t = d.u
d.verify()
print('CRASH LOG:', sh(t, 'logcat -b crash -d | tail -n 30') or 'EMPTY')
print('RECENT TOMBSTONES:', root(t, 'ls -lt /data/tombstones/ 2>/dev/null | head -n 10 || true'))
print('DISPLAY/HWC/AVC:', root(t, 'dmesg | grep -iE "avc:.*(composer|surfaceflinger|displayconfig|hwc|ktz|backlight|dri)|FATAL|panic|BUG:|WARNING:|Call trace|Oops|underflow|smmu.*fault" | head -n 25 || true'))
print('CORE PIDS:', sh(t, 'for s in surfaceflinger vendor.hwcomposer-3 vendor.tb371fc-lights mediaserver cameraserver; do printf "%s=" "$s"; pidof "$s" || echo MISSING; done; ps -A -o PID,NAME | grep -E "composer|surfaceflinger|lights|mediaserver|camera"'))
print('DEVICE TEMP CHECK:', root(t, 'ls -la /data/local/tmp/ 2>/dev/null; pm list packages -u | grep -E "tucheck|tbvideo" || echo NO_TEST_PKGS'))
print('HWC LOGCAT ERRORS:', sh(t, 'logcat -b main -b system -d | grep -iE "drmhwc|hwc3|DisplayDeviceConfig|RenderEngine|ToneMap" | grep -iE " E | W |error|fail|invalid|warn" | head -n 25 || true'))
print('SF & DISPLAY CHECK (screen off):', sh(t, 'dumpsys SurfaceFlinger | grep -E "displayBrightnessNits|hdrOutputType=|Current color mode:" | head -n 6'))
print('DISPLAY_ID_0 XML:', root(t, 'cat /vendor/etc/displayconfig/display_id_0.xml'))
