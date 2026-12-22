import gzip, hashlib, struct, sys
from pathlib import Path

sys.path.insert(0, '<PROJECT_ROOT>/build-01a291a2-r2')
import boot_read

BASE = Path('<PROJECT_ROOT>/live-1221-01a2965a-w08/boot-W11-DEVFREQ-d0c482d6.img')
NEW_KO = Path('<PROJECT_ROOT>/live-1221-01a2965a-w08/w12-pogofix/i2c-hid.ko')
OUT_DIR = Path('<PROJECT_ROOT>/live-1221-01a2965a-w08/w12-pogofix')

EXPECTED_BASE_SHA = 'd0c482d6e8c4da89b9bd97ec3e44f2b38fc5b4ed7504bc4246329b696e45e952'
EXPECTED_OLD_KO = '92b6fc3f5162ed1f83a019b5cb66e8f5c09cb966c1d3ba55668ef06035937664'
EXPECTED_NEW_KO = 'ed60b8f4fb8adcbb89d844dfb8ba2274682ce8c7089526790d62726ec01408b0'

def align(n, a):
    return (n + a - 1) & ~(a - 1)

def parse_cpio(raw):
    entries = []
    pos = 0
    while pos + 110 <= len(raw):
        assert raw[pos:pos + 6] == b'070701', f'bad cpio magic at {pos}'
        hdr = raw[pos:pos + 110]
        fsz = int(hdr[54:62], 16)
        nsz = int(hdr[94:102], 16)
        name_raw = raw[pos + 110:pos + 110 + nsz]
        name = name_raw[:-1].decode('ascii')
        doff = align(pos + 110 + nsz, 4)
        data = raw[doff:doff + fsz]
        entries.append((hdr, name_raw, name, data))
        pos = align(doff + fsz, 4)
        if name == 'TRAILER!!!':
            break
    return entries, raw[pos:]

def build_cpio(entries, tail):
    out = bytearray()
    for hdr, name_raw, name, data in entries:
        new_hdr = bytearray(hdr)
        new_hdr[54:62] = f'{len(data):08x}'.encode('ascii')
        out.extend(new_hdr)
        out.extend(name_raw)
        while len(out) % 4:
            out.append(0)
        out.extend(data)
        while len(out) % 4:
            out.append(0)
    out.extend(tail)
    return bytes(out)

def pack_once(base_bytes, new_ko_bytes):
    hdr = bytearray(base_bytes[:4096])
    magic, ksz, kaddr, rsz, raddr, ssz, saddr, tags, ps, hv = struct.unpack_from('<8s9I', hdr, 0)
    assert magic == b'ANDROID!' and ps == 4096 and hv == 2, f'unexpected boot hdr: {magic} ps={ps} hv={hv}'
    k_off = ps
    k_pages = (ksz + ps - 1) // ps
    r_off = k_off + k_pages * ps
    r_pages = (rsz + ps - 1) // ps
    rest_off = r_off + r_pages * ps
    # Check second, recovery_dtbo, dtb sizes preserved verbatim
    rest = base_bytes[rest_off:]
    ram_raw = gzip.decompress(base_bytes[r_off:r_off + rsz])
    entries, tail = parse_cpio(ram_raw)
    replaced = 0
    new_entries = []
    for e_hdr, n_raw, name, data in entries:
        if name == 'lib/modules/i2c-hid.ko':
            old_sha = hashlib.sha256(data).hexdigest()
            assert old_sha == EXPECTED_OLD_KO, f'old ko mismatch: {old_sha}'
            data = new_ko_bytes
            replaced += 1
        new_entries.append((e_hdr, n_raw, name, data))
    assert replaced == 1, f'replaced={replaced}'
    new_cpio = build_cpio(new_entries, tail)
    new_gz = gzip.compress(new_cpio, compresslevel=9, mtime=0)
    # Also check original gzip/AVB trailer: boot img might be padded or have AVB footer
    new_r_pages = (len(new_gz) + ps - 1) // ps
    struct.pack_into('<I', hdr, 16, len(new_gz))
    # Recompute boot_img_hdr_v2.id (SHA-1 of kernel/ramdisk/second/recovery_dtbo/dtb + little-endian uint32 sizes)
    ksz, _, rsz, _, ssz, _, _, page_sz, hdr_ver = struct.unpack_from('<9I', hdr, 8)
    rec_sz, _, _, dtb_sz = struct.unpack_from('<IQII', hdr, 1632)
    assert hdr_ver == 2 and page_sz == ps and ssz == 0 and rec_sz == 0
    k_blob = base_bytes[k_off:k_off + ksz]
    dtb_off_in_rest = align(ssz, ps) + align(rec_sz, ps)
    dtb_blob = rest[dtb_off_in_rest:dtb_off_in_rest + dtb_sz]
    digest = hashlib.sha1()
    for blob in (k_blob, new_gz, b'', b'', dtb_blob):
        digest.update(blob)
        digest.update(struct.pack('<I', len(blob)))
    hdr[576:596] = digest.digest()
    hdr[596:608] = b'\x00' * 12
    # Preserve exact boot image layout
    img = bytearray()
    img.extend(hdr)
    img.extend(base_bytes[k_off:r_off])
    img.extend(new_gz)
    img.extend(b'\x00' * (new_r_pages * ps - len(new_gz)))
    img.extend(rest)
    return bytes(img), len(entries), new_r_pages, r_pages

base = BASE.read_bytes()
assert hashlib.sha256(base).hexdigest() == EXPECTED_BASE_SHA, 'base boot sha mismatch'
boot_read.parse(base)
new_ko = NEW_KO.read_bytes()
assert hashlib.sha256(new_ko).hexdigest() == EXPECTED_NEW_KO, 'new ko sha mismatch'

img1, n_entries, new_rp, old_rp = pack_once(base, new_ko)
img2, _, _, _ = pack_once(base, new_ko)
assert img1 == img2, 'non-deterministic pack!'
boot_read.parse(img1)
sha = hashlib.sha256(img1).hexdigest()
out_path = OUT_DIR / f'boot-W12-POGOFIX-v2-{sha[:8]}.img'
out_path.write_bytes(img1)

# Independently unpack and verify every single entry + kernel + dtb + hdr
ps = 4096
oksz = struct.unpack_from('<I', base, 8)[0]
orsz = struct.unpack_from('<I', base, 16)[0]
nksz = struct.unpack_from('<I', img1, 8)[0]
nrsz = struct.unpack_from('<I', img1, 16)[0]
assert oksz == nksz
assert base[ps:ps+oksz] == img1[ps:ps+nksz], 'kernel changed!'
or_off = ps + ((oksz + ps - 1) // ps) * ps
nr_off = or_off
ore_off = or_off + ((orsz + ps - 1) // ps) * ps
nre_off = nr_off + ((nrsz + ps - 1) // ps) * ps
assert base[ore_off:] == img1[nre_off:], 'tail/dtb/hdr after ramdisk changed!'
# Check header only differs at ramdisk_size (bytes 16..20) and v2 id (bytes 576..596)
assert base[:16] == img1[:16], 'hdr changed before ramdisk_size!'
assert base[20:576] == img1[20:576], 'hdr changed between ramdisk_size and v2 id!'
assert base[596:ps] == img1[596:ps], 'hdr changed after v2 id!'
assert img1[596:608] == b'\x00' * 12, 'v2 id tail not zero!'

e_old, t_old = parse_cpio(gzip.decompress(base[or_off:or_off+orsz]))
e_new, t_new = parse_cpio(gzip.decompress(img1[nr_off:nr_off+nrsz]))
assert len(e_old) == len(e_new) and t_old == t_new
diffs = []
for (oh, onr, on, od), (nh, nnr, nn, nd) in zip(e_old, e_new):
    assert on == nn and onr == nnr
    assert oh[:54] == nh[:54] and oh[62:] == nh[62:]
    if od != nd:
        diffs.append((on, len(od), len(nd), hashlib.sha256(od).hexdigest()[:8], hashlib.sha256(nd).hexdigest()[:8]))
assert diffs == [('lib/modules/i2c-hid.ko', 32736, len(new_ko), EXPECTED_OLD_KO[:8], EXPECTED_NEW_KO[:8])], f'unexpected diffs: {diffs}'

print(f'PACK_W12_V2_OK path={out_path} bytes={len(img1)} sha256={sha}')
print(f'V2_ID {base[576:596].hex()} -> {img1[576:596].hex()}')
print(f'BOOT_READ_PARSE=PASS REPRODUCIBLE=YES entries={n_entries} r_pages={old_rp}->{new_rp} diffs={diffs}')
print(f'SIZE_DELTA={len(img1) - len(base)}')
