#!/usr/bin/env python3
"""Compare actual boot v2 and extracted EROFS contents with the LOS baseline."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def ramdisk(boot):
    data = boot.read_bytes()
    check(data[:8] == b'ANDROID!' and len(data) <= 96 << 20, 'invalid boot image')
    size, length = struct.unpack_from('<I4xI', data, 8)
    page, version = struct.unpack_from('<II', data, 36)
    check((page, version) == (4096, 2), 'unexpected Android boot header')
    kernel = gzip.decompress(data[page:page+size])
    check(hashlib.sha256(kernel).hexdigest() ==
          '7822b7b3a3eb61101879ef62f6ea83fa15d8533418bfd834832e1bc9a2820a69', 'kernel mismatch')
    start = page + (size + page - 1) // page * page
    buf = gzip.decompress(data[start:start+length])
    pos, files = 0, {}
    while True:
        check(buf[pos:pos+6] == b'070701', 'bad newc header')
        size = int(buf[pos+54:pos+62], 16)
        n = int(buf[pos+94:pos+102], 16)
        name = buf[pos+110:pos+109+n].decode()
        if name == 'TRAILER!!!':
            return files
        check(name not in files and n > 1, f'duplicate or invalid path {name}')
        pos = (pos + 110 + n + 3) & ~3
        files[name] = buf[pos:pos+size]
        pos = (pos + size + 3) & ~3


def audit(args, vendor):
    files = ramdisk(args.package / 'boot_a.img')
    for name in ['init', 'first_stage_init', 'bin/busybox', 'fstab.tb371fc']:
        check(files.get(name), f'missing {name}')
    modules = [Path(p).name for p in files if p.endswith('.ko')]
    loads = []
    for p, data in files.items():
        if p.endswith('/modules.load'):
            check(('/' + p).encode() in files['init'], f'unused {p}')
            for m in data.decode().splitlines():
                check(files.get(str(Path(p).parent / m)), f'missing {m}')
                loads.append(m)
    loads.extend(re.findall(r'[\w-]+\.ko', files['init'].decode()))
    scripts = list((vendor / 'etc/init').rglob('*.rc')) + list((vendor / 'bin').glob('tb371fc*.sh'))
    text = '\n'.join(p.read_text() for p in scripts if not p.is_symlink())
    loads.extend(re.findall(r'^\s*insmod /vendor/lib/modules/([\w-]+\.ko)', text, re.M))
    modules.extend(p.name for p in (vendor / 'lib/modules').rglob('*.ko'))
    expected = set(args.baseline.read_text().split())
    for kind, names in [('files', modules), ('loads', loads)]:
        counts = Counter(n[:-3].replace('-', '_') for n in names)
        check(counts == Counter(expected), f'{kind} missing {expected-counts.keys()}, '
              f'extra/duplicate {counts-Counter(expected)}')
    for name in ('adsp audio camera fingerprint power usb video').split():
        check((vendor / f'etc/init/init.tb371fc.{name}.rc').stat().st_size, name)
    for name in ('fstab0 etc/vintf/manifest.xml etc/media_codecs_c2.xml etc/audio_policy_configuration.xml '
                 'bin/qseecomd bin/pd-mapper lib64/hw/fingerprint.default.so '
                 'bin/hw/android.hardware.bluetooth-service.btlinux bin/hw/android.hardware.wifi@1.0-service '
                 'bin/hw/android.hardware.camera.provider@2.4-service_64 '
                 'bin/hw/android.hardware.gatekeeper@1.0-service-qti '
                 'bin/hw/android.hardware.biometrics.fingerprint@2.1-service '
                 'bin/hw/android.hardware.sensors@2.0-service.multihal').split():
        check((vendor/name).stat().st_size, name)
    check('LD_PRELOAD /vendor/lib64/hw/camera.qcom.so' in text and
          '/vendor/bin/tb371fc_fp_early.sh' in text, 'missing HAL startup')
    xml = (vendor/'etc/media_codecs_c2.xml').read_text()
    for codec in ('avc', 'hevc'):
        check(f'c2.v4l2.{codec}.decoder' in xml, codec)
    manifest = args.manifest.read_bytes()
    check(hashlib.sha256(manifest).hexdigest() ==
          (ROOT/'docs/resources/los-v3-manifest.sha256').read_text().split()[0], 'manifest mismatch')
    checked = {}
    for row in json.loads(manifest)['files']:
        path = row['path']
        name = Path(path).name
        targets = []
        if path.startswith('reference/codec2-sync/'):
            targets.append('tb371fc-c2-v4l2/' + path.split('/', 2)[2])
        elif path.startswith('reference/working-device/'):
            targets.append(('lib/hw/' if name.startswith('audio.') else
                            'lib64/hw/' if name.endswith('.so') else 'bin/') + name)
        elif path.startswith('reference/ack61865/') and name.endswith('.ko'):
            targets.append('lib/modules/' + name)
        elif path.startswith('wlan-fw/'):
            targets.append('/lib/firmware/' + path.split('/', 1)[1])
        elif path.startswith('firmware/qcom/sm8250/venus.'):
            if name not in ('venus.b00', 'venus.b01'):
                targets += [prefix + 'firmware/qcom/tb371fc/' + name for prefix in ('/lib/', '')]
        elif path.startswith(('firmware/qcom/sm8250/adsp', 'firmware/qcom/sm8250/slpi')):
            targets += ['/lib/' + path, 'firmware_mnt/image/' + name if name.endswith('.jsn') else path]
        elif name == 'tfa98xx_QS.cnt':
            targets.append('firmware/' + name)
        for target in targets:
            data = files[target[1:]] if target.startswith('/') else (vendor/target).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            check(digest == row['sha256'], f'hash mismatch {target}')
            checked[target] = digest
    print(json.dumps(dict(status='BUILD_ONLY', modules=len(expected), loads=len(loads),
                          checked=checked), indent=2, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--fsck', default='fsck.erofs')
    parser.add_argument('--baseline', type=Path, default=ROOT/'evidence/2026-12-12-los-v2/baseline.modules')
    args = parser.parse_args()
    subprocess.run(['python3', str(Path(__file__).with_name('verify-package.py')), str(args.package)],
                   check=True, stdout=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory() as tmp:
        vendor = Path(tmp) / 'vendor'
        subprocess.run([args.fsck, f'--extract={vendor}', str(args.package/'vendor-ufs.raw')],
                       check=True, stdout=subprocess.DEVNULL)
        audit(args, vendor)
