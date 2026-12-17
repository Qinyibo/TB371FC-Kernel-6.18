#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the complete physical vendor tree, including labels and link targets."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import xml.etree.ElementTree as ET

if not __debug__:
    raise RuntimeError("Verification requires assertions")
mode, source, binary, kind = sys.argv[1:]
version, iface, old, service = {
    'usb': ('4', 'IUsb', 'android.hardware.usb@1.2-service-qti', b'vendor.usb-hal-1-2'),
    'thermal': ('3', 'IThermal', 'android.hardware.thermal@2.0-service.qti', b'android.thermal-hal'),
}[kind]
src = Path(source)
base = Path('orig/vendor')
remove = {'bin/hw/' + old, 'etc/init/' + old + '.rc'}
exe = f'bin/hw/android.hardware.{kind}-service.tb371fc'
rc = f'etc/init/{kind}-tb371fc.rc'
xml = f'etc/vintf/manifest/{kind}-tb371fc.xml'
fc = 'etc/selinux/vendor_file_contexts'
cfg = 'vendor_configs_file'
add = {exe: (Path(binary), 0o755, 2000, f'hal_{kind}_default_exec'),
       rc: (src / f'{kind}.rc', 0o644, 0, cfg),
       xml: (src / f'{kind}.xml', 0o644, 0, cfg)}
lines = (base / fc).read_bytes().splitlines(keepends=True)
if kind == 'usb':
    index, = [i for i, line in enumerate(lines) if b'vendor_hal_usb_qti_exec' in line
              and b'gadget' not in line]
    assert rb'android\.hardware\.usb\@1\.[0-2]-service-qti' in lines[index]
else:
    index, = [i for i, line in enumerate(lines) if old.encode() in line]
    assert b'hal_thermal_default_exec' in lines[index]
lines[index] = (src / 'file_contexts').read_bytes()
contexts = b''.join(lines)


def label(name):
    return ('u:object_r:' + name + ':s0').encode()


def inventory(root):
    result = {}
    for p in [root, *root.rglob('*')]:
        st = p.lstat()
        attr = {k: os.getxattr(p, k, follow_symlinks=False)
                for k in os.listxattr(p, follow_symlinks=False)}
        data = None
        if stat.S_ISREG(st.st_mode):
            with p.open('rb') as f:
                data = hashlib.file_digest(f, 'sha256').hexdigest()
        elif p.is_symlink():
            data = os.readlink(p)
        result[str(p.relative_to(root))] = (
            st.st_mode, st.st_uid, st.st_gid, st.st_rdev, st.st_nlink, attr, data)
    return result


if mode == 'stage':
    root = Path('stage/vendor')
    for name in remove:
        (root / name).unlink()
    for name, (file, perm, gid, context) in add.items():
        p = root / name
        with p.open('xb') as f:
            f.write(file.read_bytes())
        os.chown(p, 0, gid)
        p.chmod(perm)
        os.setxattr(p, 'security.selinux', label(context))
    (root / fc).write_bytes(contexts)
else:
    assert mode == 'verify'
    root = Path('check/vendor')
    a, b = inventory(base), inventory(root)
    assert a.keys() - b.keys() == remove
    assert b.keys() - a.keys() == add.keys()
    assert {n for n in a.keys() & b.keys() if a[n] != b[n]} == {fc}
    assert a[fc][:-1] == b[fc][:-1] and (root / fc).read_bytes() == contexts
    for name, (file, perm, gid, context) in add.items():
        entry = b[name]
        assert entry[:5] == (stat.S_IFREG | perm, 0, gid, 0, 1)
        assert entry[5]['security.selinux'].rstrip(b'\0') == label(context)
        assert entry[-1] == hashlib.sha256(file.read_bytes()).hexdigest()
        print(name, entry)
    manifests = list((root / 'etc/vintf').rglob('*.xml'))
    hals = [h for p in manifests for h in ET.parse(p).iter('hal')
            if h.findtext('name') == f'android.hardware.{kind}']
    hal, = hals
    assert hal.get('format') == 'aidl' and hal.findtext('version') == version
    assert hal.findtext('fqname') == iface + '/default'
    for path in (root / 'etc/init').rglob('*.rc'):
        assert service not in path.read_bytes(), path
    print('Removed', sorted(remove), 'updated', fc, 'entries', len(b))
