import gzip
import hashlib
import json
import lzma
from pathlib import Path
import posixpath
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


R5 = Path('/mnt/d/TB371FC-release/tb371fc-last-20261116')
ORIGIN = Path('/mnt/d/TB371FC/originos-super-32m')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tool(name, *args):
    return subprocess.run([name, *args], capture_output=True, check=True).stdout


def debugfs(image, instruction):
    return tool('/usr/sbin/debugfs', '-R', instruction, str(image))


def dump(image, path, tmp):
    dest = tmp / 'artifact'
    dest.unlink(missing_ok=True)
    debugfs(image, f'dump -p {path} {dest}')
    return dest.read_bytes() if dest.is_file() else None


def ls_files(image, folder):
    data = debugfs(image, f'ls -p {folder}').decode(errors='replace')
    names = []
    for line in data.splitlines():
        fields = line.split('/')
        if len(fields) >= 7 and fields[2].startswith('100') and re.fullmatch(r'[A-Za-z0-9_.+@-]+', fields[5]):
            names.append(posixpath.join(folder, fields[5]))
    return names


def xml_facts(data):
    tree = ET.fromstring(data)
    hals = {}
    for hal in tree.findall('hal'):
        name = hal.findtext('name')
        fields = [(e.tag, (e.text or '').strip(), tuple((child.tag, (child.text or '').strip()) for child in e))
                  for e in hal if e.tag != 'name']
        hals.setdefault(name, []).append((tuple(sorted(hal.attrib.items())), tuple(sorted(fields))))
    return {'attrs': tree.attrib, 'hals': {k: sorted(v) for k, v in hals.items()}}


def inspect_partition(image, name, tmp):
    with image.open('rb') as stream:
        image_sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    folders = ('/etc/vintf', '/etc/vintf/manifest', '/etc/selinux', '/etc/init')
    paths = [p for folder in folders for p in ls_files(image, folder)]
    if name == 'vendor':
        paths += ['/lib64/egl/libGLESv2_adreno.so', '/lib64/libgsl.so', '/lib64/hw/gralloc.kona.so',
                  '/lib64/hw/vulkan.adreno.so', '/lib64/hw/audio.primary.kona.so', '/lib64/hw/camera.qcom.so',
                  '/etc/fstab.qcom', '/build.prop']
    else:
        paths += ['/etc/build.prop', '/build.prop']
    result = {'image_sha256': image_sha, 'files': {}, 'vintf': {}}
    for path in sorted(set(paths)):
        data = dump(image, path, tmp)
        if data is None:
            continue
        result['files'][path] = sha(data)
        if path.startswith('/etc/vintf/') and path.endswith('.xml'):
            try:
                result['vintf'][path] = xml_facts(data)
            except ET.ParseError:
                result['vintf'][path] = None
    return result


def inspect_init(image, tmp):
    with image.open('rb') as fd:
        header = fd.read(1660)
        if header[:8] != b'ANDROID!' or struct.unpack_from('<I', header, 40)[0] != 2:
            raise ValueError('Expected Android boot header v2')
        kernel_size, ramdisk_size, page_size = (struct.unpack_from('<I', header, i)[0] for i in (8, 16, 36))
        fd.seek(page_size + (kernel_size + page_size - 1) // page_size * page_size)
        ramdisk = gzip.decompress(fd.read(ramdisk_size))
    pos = 0
    files = {}
    init = None
    handoff = {}
    while pos + 110 <= len(ramdisk) and ramdisk[pos:pos + 6] in (b'070701', b'070702'):
        fields = [int(ramdisk[i:i + 8], 16) for i in range(pos + 6, pos + 110, 8)]
        mode, size, name_size = fields[1], fields[6], fields[11]
        name_end = pos + 110 + name_size
        name = ramdisk[pos + 110:name_end - 1].decode(errors='replace').removeprefix('./')
        if name == 'TRAILER!!!':
            break
        start = (name_end + 3) & ~3
        data = ramdisk[start:start + size]
        if mode & 0o170000 == 0o100000:
            files[name] = sha(data)
        if name == 'init':
            init = data
        if name == 'init.real':
            handoff[name] = {'sha256': sha(data), 'bytes': len(data)}
        if name == '.backup/init.xz':
            original_init = lzma.decompress(data)
            handoff[name] = {'uncompressed_sha256': sha(original_init), 'uncompressed_bytes': len(original_init)}
        pos = (start + size + 3) & ~3
    if not init:
        raise ValueError('Missing ramdisk init')
    dest = tmp / 'init.raw'
    dest.write_bytes(init)
    file_type = tool('/usr/bin/file', '-b', str(dest)).decode().strip()
    strings = tool('/usr/bin/strings', str(dest))
    markers = [x.decode() for x in (b'magiskinit', b'Magisk', b'first_stage_init', b'second_stage',
                                    b'klog', b'orig_init', b'/system/bin/init', b'/init.real', b'/proc/kmsg')
               if x in strings]
    return {'file_type': file_type, 'size': len(init), 'sha256': sha(init), 'markers': markers, 'files': files, 'handoff': handoff}


def compare(a, b):
    common = a.keys() & b.keys()
    return {'same': sorted(k for k in common if a[k] == b[k]),
            'changed': sorted(k for k in common if a[k] != b[k]),
            'r5_only': sorted(a.keys() - b.keys()), 'origin_only': sorted(b.keys() - a.keys())}


with tempfile.TemporaryDirectory(prefix='tb371fc-hal-') as directory:
    tmp = Path(directory)
    res = {}
    for key in (() if '--boot-only' in sys.argv else ('vendor', 'odm')):
        r5 = inspect_partition(R5 / f'{key}.img', key, tmp)
        origin = inspect_partition(ORIGIN / f'relabel-v2/{key}.img', key, tmp)
        file_delta = compare(r5['files'], origin['files'])
        vintf_delta = compare(r5['vintf'], origin['vintf'])
        changed_hals = {}
        for path in vintf_delta['changed']:
            if r5['vintf'][path] and origin['vintf'][path]:
                delta = compare(r5['vintf'][path]['hals'], origin['vintf'][path]['hals'])
                del delta['same']
                changed_hals[path] = delta
        res[key] = {'r5_sha256': r5['image_sha256'], 'origin_sha256': origin['image_sha256'],
                    'files': file_delta, 'vintf': vintf_delta, 'changed_hals': changed_hals}
    a = inspect_init(R5 / 'boot.img', tmp)
    b = inspect_init(ORIGIN / 'images/boot_a.img', tmp)
    delta = compare(a.pop('files'), b.pop('files'))
    res['ramdisk'] = {'r5': a, 'origin': b, 'files': delta}
    print(json.dumps(res, indent=2, sort_keys=True))
