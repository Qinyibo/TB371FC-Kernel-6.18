#!/usr/bin/env python3
"""Remove only stale UFS rules in an extracted copy of the M1 boot payload."""
from pathlib import Path
import hashlib
import os
import sys

target = 'etc/init/hw/init.target.rc'
adsp = 'etc/init/init.tb371fc.adsp.rc'
fstabs = ('etc/fstab.qcom', 'etc/fstab.tb371fc')
expected = {
    target: '554fbbb8ec320b92fe98c96dac3855792843b6f6e15d09d6ef215bf97943b5e2',
    adsp: 'f4605c56740ab7a8509af560959aaae01b3595929517091ac271686990e5a9f7',
    **dict.fromkeys(fstabs, '3a63c29cf5ea5cbd08b71b2e895758cc79920f3d0a9d4c718bfc40960daa8f56')
}
old = '/platform/soc/1d84000.ufshc'
native = '/platform/soc@0/1d84000.ufshc'
persist = '/dev/block/bootdevice/by-name/persist'
fw = {'modem', 'dsp', 'bluetooth'}


def migrate(name, data):
    if name == target:
        assert data.count(old) == 4
        return data.replace(old, native)
    if name == adsp:
        # This service must get the read-only registry before its first copy.
        line = '    mount ext4 /dev/block' + native + '/by-name/persist /mnt/vendor/persist '
        assert data.count(line) == 2
        data = data.replace(line + 'noatime nosuid nodev\n', '')
        assert data.count(line) == 1
        assert data.index(line + 'ro ') < data.index('cp -a /mnt/vendor/persist/sensors/')
        return data
    assert name in fstabs and data.count(persist) == 1
    found = set()
    result = []
    for line in data.splitlines(keepends=True):
        if line.startswith(persist + ' '):
            continue
        if line.startswith('/dev/block/bootdevice/by-name/'):
            src, dst, fs, flags, opts = line.split()
            part = Path(src).name
            assert part in fw and part not in found
            assert 'ro' in flags.split(',') and opts == 'wait,slotselect'
            found.add(part)
            line = line.replace('/dev/block/bootdevice/by-name/', '/dev/block/by-name/')
        result.append(line)
    assert found == fw
    return ''.join(result)


def inspect(root):
    items = {}
    for p in [root, *root.rglob('*')]:
        s = p.lstat()
        attrs = {k: os.getxattr(p,k,follow_symlinks=False)
                 for k in os.listxattr(p,follow_symlinks=False)}
        val = None
        if p.is_symlink():
            val = os.readlink(p)
        elif p.is_file():
            val = hashlib.sha256(p.read_bytes()).hexdigest()
        items[str(p.relative_to(root))] = (s.st_mode,s.st_uid,s.st_gid,s.st_rdev,s.st_nlink,attrs,val)
    return items


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    mode, base, dest = sys.argv[1:]
    base, dest = Path(base), Path(dest)
    assert mode in ('stage','verify')
    a = inspect(base)
    assert (dest/fstabs[0]).samefile(dest/fstabs[1])
    for name, sha in expected.items():
        assert a[name][-1] == sha, name
        data = migrate(name, (base/name).read_text()).encode()
        if mode == 'stage' and name != fstabs[1]:
            (dest/name).write_bytes(data)
        a[name] = (*a[name][:-1],hashlib.sha256(data).hexdigest())
    b = inspect(dest)
    assert a.keys() == b.keys()
    for name in a:
        # ext4 exposes mode 0777 on symlinks. Check the original EROFS
        # mode exactly on the final image, along with every other field.
        want = a[name]
        if mode == 'stage' and (base/name).is_symlink():
            want = (0o120777, *want[1:])
        assert want == b[name], (name,want,b[name])
    print(mode, len(b), 'entries, changed content only:', *expected)
