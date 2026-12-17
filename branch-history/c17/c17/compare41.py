#!/usr/bin/env python3
"""Classify differences against the pinned #41 Image without modifying either input."""
import gzip
import hashlib
from pathlib import Path
import struct
import sys


def check(condition, reason):
    if not condition:
        raise SystemExit(reason)


def compare(parent, rebuilt):
    data = parent.read_bytes()
    check(hashlib.sha256(data).hexdigest() ==
          'd3e6bbbe63797af1453c54ac2041c34ca1f0479d7dfa7bd38b15f6c16a8bd932',
          'unexpected reference')
    a = gzip.decompress(data)
    b = gzip.decompress(rebuilt.read_bytes())
    check(len(a) == len(b) == 50391048, 'image length changed')
    count = 0
    last = 0
    note = struct.pack('<III4s', 4, 20, 3, b'GNU\0')
    for offset, name in ((0x168c2f0, 'vdso'), (0x168e254, 'vdso32'),
                         (0x2632f0c, 'vmlinux'), (0x28c6e80, 'dev'),
                         (0x28c6ef4, 'dev/console'), (0x28c6f70, 'root')):
        if offset < 0x28c6e80:
            start, end = offset, offset + 20
            for image in (a, b):
                check(image[start-len(note):start] == note, 'not a GNU build ID')
        else:
            start, end = offset + 46, offset + 54
            for image in (a, b):
                check(image[offset:offset+6] == b'070701' and
                      image[offset+110:].startswith(name.encode()+b'\0'), 'bad newc entry')
                int(image[start:end], 16)
        check(a[last:start] == b[last:start], f'unexpected difference before {name}')
        old, new = a[start:end], b[start:end]
        count += sum(x != y for x, y in zip(old, new))
        print(hex(start), name, *([x.hex() for x in (old, new)] if len(old) == 20
                                  else [int(x, 16) for x in (old, new)]))
        last = end
    check(a[last:] == b[last:], 'unexpected difference after last mtime')
    print(f'{count} bytes differ, confined to GNU build IDs and newc mtimes')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
