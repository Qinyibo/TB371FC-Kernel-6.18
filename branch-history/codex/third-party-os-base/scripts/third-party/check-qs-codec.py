#!/usr/bin/env python3
"""Pin the supervised QS codec and compare every imported symbol to the target."""
import hashlib
from pathlib import Path
import struct
import sys

data = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(data).hexdigest() != '35d27942324d2db3c54e67872beaf88c2420165baa68c8ae2129a457926048a8':
    sys.exit('Expected the verified TB371FC four-QS module with MTP guard')
symbols = {}
for line in Path(sys.argv[2]).read_text().splitlines():
    crc, name, *_ = line.split()
    symbols[name] = int(crc, 16)

# The pinned ELF is arm64 little-endian with 64-byte __versions records.
head = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
headers = [struct.unpack_from('<IIQQQQIIQQ', data, head[6] + head[11] * i)
           for i in range(head[12])]


def section(header):
    return data[header[4]:header[4] + header[5]]


strings = section(headers[head[13]])
versions = next(section(h) for h in headers if strings[h[0]:].split(b'\0', 1)[0] == b'__versions')
for crc, name in struct.iter_unpack('<Q56s', versions):
    name = name.split(b'\0', 1)[0].decode()
    if symbols.get(name) != crc:
        sys.exit(f'QS symbol missing or CRC mismatch: {name}')
print(f'QS MTP guard module: {len(versions) // 64} symbol CRCs matched')
