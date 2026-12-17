import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


inspector = Path(__file__).parent / 'TB371FC-Kernel-Evolution/scripts/inspect-boot-v2.py'
page = 2048
contents = (b'kernel', b'ramdisk-content', b'second', b'overlay-recovery', b'dtb-content')
header = bytearray(page)
header[:8] = b'ANDROID!'
for offset, value in {8: len(contents[0]), 16: len(contents[1]), 24: len(contents[2]), 36: page, 40: 2,
                      44: (11 << 25) | (2 << 18) | (3 << 11), 1632: len(contents[3]), 1644: 1660,
                      1648: len(contents[4])}.items():
    struct.pack_into('<I', header, offset, value)
struct.pack_into('<Q', header, 1636, 4 * page)
fixture = bytes(header) + b''.join(c.ljust(page, b'\0') for c in contents[:-1]) + contents[-1]


def invoke(*paths):
    return subprocess.run([sys.executable, str(inspector), *map(str, paths)], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as directory:
    good = Path(directory) / 'valid.img'
    good.write_bytes(fixture)
    completed = invoke(good, good)
    assert completed.returncode == 0, completed.stderr
    rows = json.loads(completed.stdout)
    assert len(rows) == 2 and rows[0] == rows[1]
    row = rows[0]
    assert row['file'] == good.name and row['header_version'] == 2 and row['page_size'] == page
    assert row['os_version'] == '11.2.3'
    assert row['sha256'] == hashlib.sha256(fixture).hexdigest()
    for label, data in zip(('kernel', 'ramdisk', 'second', 'recovery_dtbo', 'dtb'), contents, strict=True):
        assert row[label + '_size'] == len(data)
        assert row[label + '_sha256'] == hashlib.sha256(data).hexdigest()
    bad = good.with_name('bad.img')
    variants = (('magic', b'NOTBOOT!' + fixture[8:]), ('DTB extends', fixture[:-1]),
                ('header version', fixture[:40] + struct.pack('<I', 3) + fixture[44:]),
                ('invalid page size', fixture[:36] + struct.pack('<I', 4095) + fixture[40:]),
                ('invalid v2 header size', fixture[:1644] + struct.pack('<I', 1664) + fixture[1648:]),
                ('invalid recovery DTBO offset', fixture[:1636] + struct.pack('<Q', 4 * page + 1) + fixture[1644:]))
    for message, data in variants:
        bad.write_bytes(data)
        completed = invoke(good, bad)
        assert completed.returncode != 0 and not completed.stdout and message in completed.stderr, completed


r5 = '/mnt/d/TB371FC-release/tb371fc-last-20261116/boot.img'
origin = '/mnt/d/TB371FC/originos-super-32m/images/boot_a.img'
keep = '/mnt/d/TB371FC-release/ColorOS16_TB371FC_KEEP_jingling_20261107_CANDIDATE/images/boot_a.img'
completed = invoke(r5, origin, keep)
assert completed.returncode == 0, completed.stderr
r5, origin, keep = json.loads(completed.stdout)
assert [r['sha256'] for r in (r5, origin, keep)] == [
    '9cce59f34b1c67cfbfbd0fbc4b8947788d9520e35580f50ca9bfd4fb6e341a21',
    'f9c0bc5709d9c4d2c9a09b03e923d0e3d4e2aaec72d71793b6e42c4a0139987d',
    '5b4acefcc109ece2d3b84ce646b3496de6dfe2dc4b33d459bd2557d4d9a38b3a',
]
assert r5['kernel_sha256'] == origin['kernel_sha256'] != keep['kernel_sha256']
assert r5['dtb_sha256'] == origin['dtb_sha256'] != keep['dtb_sha256']
assert r5['ramdisk_sha256'] == keep['ramdisk_sha256'] != origin['ramdisk_sha256']
assert all(r['page_size'] == 4096 and r['os_version'] == '11.0.0' for r in (r5, origin, keep))
print('PASS: valid synthetic v2, 6 malformed v2 cases, 3 archived boot samples')
