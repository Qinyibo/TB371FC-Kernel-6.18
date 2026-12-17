import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile


R5 = Path('/mnt/d/TB371FC-release/tb371fc-last-20261116')
ORIGIN = Path('/mnt/d/TB371FC/originos-super-32m')


def run(tool, args):
    return subprocess.run([tool, *args], capture_output=True, check=True, text=True).stdout


def ext_read(image, instruction):
    return run('/usr/sbin/debugfs', ['-R', instruction, str(image)])


def inspect_vendor(image, scratch):
    with image.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    props = ext_read(image, 'cat /build.prop')
    keys = ('ro.vendor.build.version.release', 'ro.vendor.build.version.sdk', 'ro.board.first_api_level')
    settings = dict(line.split('=', 1) for line in props.splitlines() if line.split('=', 1)[0] in keys)
    manifest = ext_read(image, 'cat /etc/vintf/manifest.xml')
    target_levels = re.findall(r'<(manifest|kernel)[^>]*?target-level="(\d+)"', manifest)
    modules = {}
    for name in ext_read(image, 'cat /lib/modules/modules.load').splitlines():
        if not re.fullmatch(r'[\w.-]+\.ko', name):
            continue
        dest = scratch / name
        if dest.exists():
            dest.unlink()
        ext_read(image, f'dump /lib/modules/{name} {dest}')
        if not dest.is_file():
            modules[name] = {'error': 'module not present at /lib/modules entry'}
            continue
        payload = dest.read_bytes()
        facts = {'sha256': hashlib.sha256(payload).hexdigest(), 'magic': payload[:4].hex()}
        if payload.startswith(b'\x7fELF'):
            info = run('/usr/bin/readelf', ['-p', '.modinfo', str(dest)])
            sections = run('/usr/bin/readelf', ['-WS', str(dest)])
            vermagic = re.search(r'^\s*\[\s*\w+\]\s+vermagic=(.*)$', info, re.M)
            facts['vermagic'] = vermagic.group(1) if vermagic else None
            facts['versions_section'] = bool(re.search(r'\b__versions\b', sections))
        modules[name] = facts
    return {'sha256': digest, 'settings': settings, 'target_levels': target_levels, 'modules': modules}


def inspect_ramdisk(image):
    with image.open('rb') as stream:
        header = stream.read(4096)
        if not header.startswith(b'ANDROID!') or struct.unpack_from('<I', header, 40)[0] != 2:
            raise ValueError('Expected Android boot header v2')
        kernel_len, ramdisk_len, page = (struct.unpack_from('<I', header, x)[0] for x in (8, 16, 36))
        stream.seek(page + (kernel_len + page - 1) // page * page)
        ramdisk = stream.read(ramdisk_len)
    if not ramdisk.startswith(b'\x1f\x8b'):
        return {'ramdisk_magic': ramdisk[:4].hex()}
    data = gzip.decompress(ramdisk)
    pos = 0
    selected = {}
    while pos + 110 <= len(data) and data[pos:pos + 6] in (b'070701', b'070702'):
        fields = [int(data[i:i + 8], 16) for i in range(pos + 6, pos + 110, 8)]
        size, name_len = fields[6], fields[11]
        name_end = pos + 110 + name_len
        name = data[pos + 110:name_end - 1].decode('utf-8', errors='replace')
        if name == 'TRAILER!!!':
            break
        start = (name_end + 3) & ~3
        content = data[start:start + size]
        pos = (start + size + 3) & ~3
        base = name.rsplit('/', 1)[-1]
        if base.startswith('fstab') or base in ('init', 'init.rc', 'init.qcom.rc'):
            selected[name] = hashlib.sha256(content).hexdigest()
    return {'ramdisk_magic': ramdisk[:4].hex(), 'selected_files': selected}


with tempfile.TemporaryDirectory(prefix='tb371fc-offline-') as directory:
    scratch = Path(directory)
    result = {'r5': {'vendor': inspect_vendor(R5 / 'vendor.img', scratch),
                     'ramdisk': inspect_ramdisk(R5 / 'boot.img')},
              'origin_iter35': {'vendor': inspect_vendor(ORIGIN / 'relabel-v2/vendor.img', scratch),
                                'ramdisk': inspect_ramdisk(ORIGIN / 'images/boot_a.img')}}
    print(json.dumps(result, indent=2))
