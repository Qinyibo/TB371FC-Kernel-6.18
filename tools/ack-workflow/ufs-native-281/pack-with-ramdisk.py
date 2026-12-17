"""Replace only the ramdisk and the dependent boot-v2 header fields."""

import hashlib
from pathlib import Path
import struct
import sys


PAGE = 4096
SIZE = 96 * 1024**2
BASE_SHA = "36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04"


def align(length):
    return (length + PAGE - 1) & ~(PAGE - 1)


def boot_id(kernel, ramdisk, fdt):
    sha = hashlib.sha1(usedforsecurity=False)
    for payload in (kernel, ramdisk, b"", b"", fdt):
        sha.update(payload)
        sha.update(struct.pack("<I", len(payload)))
    return sha.digest().ljust(32, b"\0")


def split(image):
    head = image[:PAGE]
    if head[:8] != b"ANDROID!" or struct.unpack_from("<II", head, 36) != (PAGE, 2):
        raise ValueError("Expected Android boot v2 / 4 KiB header")
    if struct.unpack_from("<I", head, 24) != (0,) or struct.unpack_from("<IQI", head, 1632) != (0, 0, 1660):
        raise ValueError("Unexpected second-stage or embedded recovery DTBO")
    position = PAGE
    payloads = []
    for field in (8, 16, 1648):
        size, = struct.unpack_from("<I", head, field)
        if not size or position + align(size) > len(image):
            raise ValueError("Invalid boot payload bounds")
        payloads.append(image[position:position + size])
        position += align(size)
    if any(image[position:]) or head[576:608] != boot_id(*payloads):
        raise ValueError("Boot payload ID or padding mismatch")
    return head, *payloads


source, ramdisk_file, output = map(Path, sys.argv[1:])
original = source.read_bytes()
if len(original) != SIZE or hashlib.sha256(original).hexdigest() != BASE_SHA:
    raise SystemExit("Ordinary boot baseline does not match pinned test-277")
head, kernel, _, fdt = split(original)
ramdisk = ramdisk_file.read_bytes()
if ramdisk[:2] != b"\x1f\x8b":
    raise SystemExit("No gzip header on replacement ramdisk")
new_head = bytearray(head)
struct.pack_into("<I", new_head, 16, len(ramdisk))
new_head[576:608] = boot_id(kernel, ramdisk, fdt)
image = bytes(new_head) + b"".join(x.ljust(align(len(x)), b"\0") for x in (kernel, ramdisk, fdt))
if len(image) > SIZE:
    raise SystemExit("Image would exceed boot_a capacity")
image = image.ljust(SIZE, b"\0")
with output.open("xb") as stream:
    stream.write(image)
readback = output.read_bytes()
if split(readback) != (bytes(new_head), kernel, ramdisk, fdt):
    raise SystemExit("Repacked image mismatch")
print(f"{hashlib.sha256(readback).hexdigest()}  {output.name}")
