import gzip
from hashlib import sha1, sha256
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

source, destination = map(Path, sys.argv[1:])
original = source.read_bytes()
assert len(original) == 100663296
assert sha256(original).hexdigest() == "cf8336ce99ff84008b8686ddcbc33fb82ec5dbb73ca36be4e8d83ba4ab1a111b"
assert original[:8] == b"ANDROID!"
(uncompressed_size,) = unpack_from("<I", original, 8)
(ramdisk_size,) = unpack_from("<I", original, 16)
(second_size,) = unpack_from("<I", original, 24)
page, version = unpack_from("<II", original, 36)
recovery_dtbo_size, recovery_dtbo_offset, header_size, dtb_size = unpack_from("<IQII", original, 1632)
assert (page, version, second_size, recovery_dtbo_size, recovery_dtbo_offset, header_size) == (4096, 2, 0, 0, 0, 1660)

def aligned(size):
    return (size + page - 1) // page * page

def padded(segment):
    return segment.ljust(aligned(len(segment)), b"\0")

def legacy_id(parts):
    digest = sha1(usedforsecurity=False)
    for part in parts:
        digest.update(part)
        digest.update(pack("<I", len(part)))
    return digest.digest().ljust(32, b"\0")

kernel = original[page:page + uncompressed_size]
ramdisk_start = page + aligned(uncompressed_size)
ramdisk = original[ramdisk_start:ramdisk_start + ramdisk_size]
dtb_start = ramdisk_start + aligned(ramdisk_size)
dtb = original[dtb_start:dtb_start + dtb_size]
assert kernel[56:60] == b"ARMd" and dtb[:4] == b"\xd0\r\xfe\xed"
assert not any(original[dtb_start + aligned(dtb_size):]), "unexpected control partition tail"
assert legacy_id((kernel, ramdisk, b"", b"", dtb)) == original[576:608], "unexpected source image ID"

compressed = gzip.compress(kernel, compresslevel=6, mtime=0)
assert gzip.decompress(compressed) == kernel
header = bytearray(original[:page])
pack_into("<I", header, 8, len(compressed))
header[576:608] = legacy_id((compressed, ramdisk, b"", b"", dtb))
assert header[:8] == original[:8] and header[12:576] == original[12:576] and header[608:] == original[608:page]
image = (bytes(header) + padded(compressed) + padded(ramdisk) + padded(dtb)).ljust(len(original), b"\0")
assert len(image) == len(original)
new_ramdisk_start = page + aligned(len(compressed))
assert image[new_ramdisk_start:new_ramdisk_start + len(ramdisk)] == ramdisk
new_dtb_start = new_ramdisk_start + aligned(len(ramdisk))
assert image[new_dtb_start:new_dtb_start + len(dtb)] == dtb
with destination.open("xb") as file:
    file.write(image)
digest = sha256(image).hexdigest()
destination.with_name("SHA256SUMS").write_text(f"{digest}  {destination.name}\n", encoding="ascii")
print(f"Image: {uncompressed_size} raw -> {len(compressed)} gzip; ramdisk {len(ramdisk)} and DTB {len(dtb)} identical.")
print(f"{len(image)} bytes, SHA-256 {digest}")
