import gzip
import json
from pathlib import Path
import struct


image = Path('/mnt/d/TB371FC-release/tb371fc-last-20261116/boot.img')
with image.open('rb') as stream:
    header = stream.read(1660)
    assert header.startswith(b'ANDROID!') and struct.unpack_from('<I', header, 40)[0] == 2
    kernel_len, ramdisk_len, page = (struct.unpack_from('<I', header, p)[0] for p in (8, 16, 36))
    stream.seek(page + (kernel_len + page - 1) // page * page)
    ramdisk = gzip.decompress(stream.read(ramdisk_len))

pos = 0
while ramdisk[pos:pos + 6] in (b'070701', b'070702'):
    fields = [int(ramdisk[i:i + 8], 16) for i in range(pos + 6, pos + 110, 8)]
    length, name_len = fields[6], fields[11]
    end = pos + 110 + name_len
    name = ramdisk[pos + 110:end - 1]
    pos = (end + 3) & ~3
    if name == b'fstab.qcom':
        fstab = ramdisk[pos:pos + length].decode()
        break
    pos = (pos + length + 3) & ~3
else:
    raise ValueError('fstab.qcom was not found in the archived ramdisk')

selected_flags = {'first_stage_mount', 'logical', 'slotselect', 'latemount', 'formattable', 'avb', 'fileencryption', 'wait'}
output = []
for line in fstab.splitlines():
    values = line.split('#', 1)[0].split()
    if len(values) != 5:
        continue
    _, mount, fs_type, mount_flags, fs_mgr_flags = values
    if mount not in ('/system', '/vendor', '/odm', '/product', '/system_ext', '/metadata', '/data'):
        continue
    output.append({'mount': mount, 'fs_type': fs_type,
                   'read_only': 'ro' in mount_flags.split(','),
                   'flags': [flag.split('=', 1)[0] for flag in fs_mgr_flags.split(',') if flag.split('=', 1)[0] in selected_flags]})
print(json.dumps(output, indent=2))
