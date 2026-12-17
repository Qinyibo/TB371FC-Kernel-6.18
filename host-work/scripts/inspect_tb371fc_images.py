import hashlib
import json
import pathlib
import struct
import sys


def inspect_image(path):
    with path.open('rb') as stream:
        header = stream.read(4096)
        stream.seek(-64, 2)
        footer = stream.read(64)
        stream.seek(0)
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    info = {'image': path.name, 'bytes': path.stat().st_size, 'sha256': digest}
    if header.startswith(b'ANDROID!'):
        version = struct.unpack_from('<I', header, 40)[0]
        info.update(format='Android boot', header_version=version)
        if version <= 2:
            kernel, ramdisk, second, page, os = (struct.unpack_from('<I', header, offset)[0] for offset in (8, 16, 24, 36, 44))
            info.update(kernel_bytes=kernel, ramdisk_bytes=ramdisk, second_bytes=second, page_bytes=page)
            if version == 2:
                info['dtb_bytes'] = struct.unpack_from('<I', header, 1648)[0]
                recovery_dtbo = struct.unpack_from('<I', header, 1632)[0]
                def aligned(length):
                    return (length + page - 1) // page * page
                offset = page
                with path.open('rb') as stream:
                    for kind, length in (('kernel', kernel), ('ramdisk', ramdisk), ('second', second),
                                         ('recovery_dtbo', recovery_dtbo), ('dtb', info['dtb_bytes'])):
                        if length:
                            stream.seek(offset)
                            payload = stream.read(length)
                            if len(payload) != length:
                                raise ValueError(f'Truncated {kind} in {path.name}')
                            info[kind + '_sha256'] = hashlib.sha256(payload).hexdigest()
                            if kind == 'dtb':
                                info['dtb_magic'] = payload[:4].hex()
                        offset += aligned(length)
        elif version in (3, 4):
            kernel, ramdisk, os = struct.unpack_from('<III', header, 8)
            info.update(kernel_bytes=kernel, ramdisk_bytes=ramdisk)
        else:
            os = 0
        if os:
            info['boot_header_os'] = list((os >> shift) & 127 for shift in (25, 18, 11))
        else:
            info['boot_header_os'] = None
    elif header.startswith(b'\xd7\xb7\xab\x1e'):
        size, hdr, entry, count, offset, page, version = struct.unpack_from('>7I', header, 4)
        info.update(format='Android DT table', table_bytes=size, header_bytes=hdr,
                    entry_bytes=entry, entries=count, entry_offset=offset, page_bytes=page, table_version=version)
    elif header[1024:1028] == b'\xe2\xe1\xf5\xe0':
        info['format'] = 'EROFS'
    elif header[1080:1082] == b'\x53\xef':
        info['format'] = 'ext4 family'
    if footer.startswith(b'AVBf'):
        major, minor, original, avb_offset, avb_size = struct.unpack_from('>IIQQQ', footer, 4)
        info.update(avb_footer=f'{major}.{minor}', original_bytes=original,
                    avb_vbmeta_offset=avb_offset, avb_vbmeta_bytes=avb_size)
    return info


for arg in sys.argv[1:]:
    print(json.dumps(inspect_image(pathlib.Path(arg))))
