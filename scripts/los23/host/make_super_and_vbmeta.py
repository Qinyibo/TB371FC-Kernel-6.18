#!/usr/bin/env python3
"""
Pure-Python Android super.img (liblp v10.0 + Android Sparse) and
AVB0 disabled vbmeta.img generator for Lenovo TB371FC UFS native boot.

Also supports patching the single mount_all fstab path inside system.raw
in-place (/fstab.tb371fc -> /vendor/fstab0).
"""

import argparse
import hashlib
import os
import shutil
import stat
import struct
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

# --- AVB0 constants ---
AVB_MAGIC = b"AVB0"
AVB_FLAG_HASHTREE_DISABLED = 1 << 0
AVB_FLAG_VERIFICATION_DISABLED = 1 << 1

# --- liblp v10.0 constants ---
LP_PARTITION_RESERVED_BYTES = 4096
LP_METADATA_GEOMETRY_MAGIC = 0x616C4467
LP_METADATA_GEOMETRY_SIZE = 4096
LP_METADATA_HEADER_MAGIC = 0x414C5030
LP_METADATA_MAJOR_VERSION = 10
LP_METADATA_MINOR_VERSION = 0
LP_METADATA_HEADER_SIZE = 128
LP_TARGET_TYPE_LINEAR = 0
LP_PARTITION_ATTR_READONLY = 1 << 0
LP_SECTOR_SIZE = 512
LP_BLOCK_SIZE = 4096
LP_ALIGNMENT = 1024 * 1024  # 1 MiB
LP_METADATA_MAX_SIZE = 65536
LP_SLOT_COUNT = 2
LP_SUPER_SIZE = 0x300000000  # 12 GiB (verified on TB371FC device01)
LP_GROUP_MAX_SIZE = LP_SUPER_SIZE - 4 * LP_ALIGNMENT

# --- Android Sparse constants ---
SPARSE_HEADER_MAGIC = 0xED26FF3A
SPARSE_HEADER_SIZE = 28
CHUNK_HEADER_SIZE = 12
CHUNK_TYPE_RAW = 0xCAC1
CHUNK_TYPE_DONT_CARE = 0xCAC3
MAX_RAW_CHUNK_BYTES = 64 * 1024 * 1024  # 64 MiB per sparse raw chunk
COPY_BUFFER_SIZE = 1024 * 1024


@contextmanager
def staged_output(path: Path):
    # Publish only after the writer closes successfully.
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected a regular output file: {path}")
    with TemporaryDirectory(prefix=".ufs-image-", dir=path.parent) as work:
        temporary = Path(work) / path.name
        yield temporary
        temporary.replace(path)


def reject_alias(path: Path, *inputs: Path) -> None:
    for source in inputs:
        if path.resolve() == source.resolve() or (path.exists() and source.exists() and path.samefile(source)):
            raise ValueError(f"Output overlaps another image: {path} and {source}")


def make_disabled_vbmeta(out_path: Path) -> None:
    """Create a standard 64 KiB AVB0 vbmeta image with flags=3 (verification & hashtree disabled)."""
    header = bytearray(256)
    struct.pack_into(">4sII", header, 0, AVB_MAGIC, 1, 0)  # magic, ver 1.0
    # authentication_data_block_size = 0, auxiliary_data_block_size = 0
    # algorithm_type = 0 (NONE)
    # flags at offset 120 (uint32 big-endian)
    struct.pack_into(">I", header, 120, AVB_FLAG_HASHTREE_DISABLED | AVB_FLAG_VERIFICATION_DISABLED)
    release = b"avbtool 1.2.0-tb371fc-disabled"
    header[128:128 + len(release)] = release
    blob = bytes(header) + b"\x00" * (65536 - len(header))
    with staged_output(out_path.resolve()) as temporary:
        temporary.write_bytes(blob)
    print(f"Wrote {out_path} ({len(blob)} bytes, sha256={hashlib.sha256(blob).hexdigest()})")


def build_lp_geometry() -> bytes:
    body = bytearray(struct.pack(
        "<II32sIII",
        LP_METADATA_GEOMETRY_MAGIC,
        52,
        b"\x00" * 32,
        LP_METADATA_MAX_SIZE,
        LP_SLOT_COUNT,
        LP_BLOCK_SIZE,
    ))
    body[8:40] = hashlib.sha256(body).digest()
    return bytes(body).ljust(LP_METADATA_GEOMETRY_SIZE, b"\0")


def pack_name36(name: str) -> bytes:
    raw = name.encode("ascii")
    if len(raw) > 36:
        raise ValueError(f"Name too long: {name}")
    return raw + b"\x00" * (36 - len(raw))


def build_lp_metadata(part_specs: list[tuple[str, int, int]]) -> bytes:
    """
    part_specs: list of (name, start_sector, num_sectors)
    Returns a 65536-byte padded LpMetadata slot blob.
    """
    # Group 0: "default" (required by liblp), Group 1: "qti_dynamic_partitions_a"
    groups_data = b"".join([
        struct.pack("<36sIQ", pack_name36("default"), 0, 0),
        struct.pack("<36sIQ", pack_name36("qti_dynamic_partitions_a"), 0, LP_GROUP_MAX_SIZE),
    ])
    parts_data = b""
    extents_data = b""
    for idx, (name, start_sector, num_sectors) in enumerate(part_specs):
        parts_data += struct.pack(
            "<36sIIII",
            pack_name36(name),
            LP_PARTITION_ATTR_READONLY,
            idx,   # first_extent_index
            1,     # num_extents
            1,     # group_index = qti_dynamic_partitions_a
        )
        extents_data += struct.pack(
            "<QIQI",
            num_sectors,
            LP_TARGET_TYPE_LINEAR,
            start_sector,
            0,  # target_source = super block device 0
        )

    bdev_data = struct.pack(
        "<QIIQ36sI",
        LP_ALIGNMENT // LP_SECTOR_SIZE,  # first_logical_sector = 2048 (1 MiB)
        LP_ALIGNMENT,
        0,
        LP_SUPER_SIZE,
        pack_name36("super"),
        0,
    )

    off_parts = 0
    off_extents = off_parts + len(parts_data)
    off_groups = off_extents + len(extents_data)
    off_bdevs = off_groups + len(groups_data)
    tables = parts_data + extents_data + groups_data + bdev_data
    tables_cksum = hashlib.sha256(tables).digest()

    header = bytearray(struct.pack(
        "<IHHI32sI32sIIIIIIIIIIII",
        LP_METADATA_HEADER_MAGIC,
        LP_METADATA_MAJOR_VERSION,
        LP_METADATA_MINOR_VERSION,
        LP_METADATA_HEADER_SIZE,
        bytes(32),
        len(tables),
        tables_cksum,
        off_parts, len(part_specs), 52,
        off_extents, len(part_specs), 24,
        off_groups, 2, 48,
        off_bdevs, 1, 64,
    ))
    header[12:44] = hashlib.sha256(header).digest()
    blob = bytes(header) + tables
    if len(blob) > LP_METADATA_MAX_SIZE:
        raise ValueError(f"Metadata too large: {len(blob)}")
    return blob.ljust(LP_METADATA_MAX_SIZE, b"\0")


def align_up(val: int, align: int) -> int:
    return (val + align - 1) & ~(align - 1)


def open_raw(path: Path):
    if not path.is_file():
        raise ValueError(f"Expected a regular input file: {path}")
    return path.open("rb")


def raw_size(image) -> int:
    info = os.fstat(image.fileno())
    if not stat.S_ISREG(info.st_mode) or not info.st_size or info.st_size % LP_BLOCK_SIZE:
        raise ValueError(f"Expected a nonempty regular image aligned to {LP_BLOCK_SIZE} bytes: {image.name}")
    if image.read(4) == struct.pack("<I", SPARSE_HEADER_MAGIC):
        raise ValueError(f"Expected a raw image; found Android Sparse: {image.name}")
    image.seek(0)
    return info.st_size


def partition_layout(system, vendor):
    sys_size, vnd_size = raw_size(system), raw_size(vendor)
    vnd_offset = align_up(LP_ALIGNMENT + sys_size, LP_ALIGNMENT)
    if vnd_offset + vnd_size > LP_SUPER_SIZE or sys_size + vnd_size > LP_GROUP_MAX_SIZE:
        raise ValueError("Images exceed the TB371FC super layout or A-slot group capacity")
    return (
        ("system_a", LP_ALIGNMENT // LP_SECTOR_SIZE, sys_size // LP_SECTOR_SIZE),
        ("vendor_a", vnd_offset // LP_SECTOR_SIZE, vnd_size // LP_SECTOR_SIZE),
    )


def make_super_sparse(system_raw: Path, vendor_raw: Path, out_super: Path) -> None:
    reject_alias(out_super, system_raw, vendor_raw)
    out_super = out_super.resolve()
    with open_raw(system_raw) as system, open_raw(vendor_raw) as vendor:
        parts = partition_layout(system, vendor)
        geom = build_lp_geometry()
        slot_a, slot_b = build_lp_metadata(parts), build_lp_metadata([])
        metadata = (bytes(LP_PARTITION_RESERVED_BYTES) + geom * 2 + (slot_a + slot_b) * 2)
        chunks = [(CHUNK_TYPE_RAW, LP_ALIGNMENT, metadata.ljust(LP_ALIGNMENT, b"\0"))]
        offset = LP_ALIGNMENT
        for (name, start, sectors), image in zip(parts, (system, vendor)):
            start, size = start * LP_SECTOR_SIZE, sectors * LP_SECTOR_SIZE
            print(f"  {name}: offset={start} bytes, size={size} bytes")
            if start > offset:
                chunks.append((CHUNK_TYPE_DONT_CARE, start - offset, None))
            for pos in range(0, size, MAX_RAW_CHUNK_BYTES):
                chunks.append((CHUNK_TYPE_RAW, min(size - pos, MAX_RAW_CHUNK_BYTES), image))
            offset = start + size
        if offset < LP_SUPER_SIZE:
            chunks.append((CHUNK_TYPE_DONT_CARE, LP_SUPER_SIZE - offset, None))

        with staged_output(out_super) as temporary, temporary.open("wb") as out:
            out.write(struct.pack(
                "<IHHHHIIII", SPARSE_HEADER_MAGIC, 1, 0, SPARSE_HEADER_SIZE,
                CHUNK_HEADER_SIZE, LP_BLOCK_SIZE, LP_SUPER_SIZE // LP_BLOCK_SIZE, len(chunks), 0,
            ))
            for kind, size, source in chunks:
                total = CHUNK_HEADER_SIZE + (size if kind == CHUNK_TYPE_RAW else 0)
                out.write(struct.pack("<HHII", kind, 0, size // LP_BLOCK_SIZE, total))
                if isinstance(source, bytes):
                    out.write(source)
                elif source is not None:
                    for pos in range(0, size, COPY_BUFFER_SIZE):
                        length = min(size - pos, COPY_BUFFER_SIZE)
                        data = source.read(length)
                        if len(data) != length:
                            raise OSError(f"Input image became shorter: {source.name}")
                        out.write(data)

    print(f"Wrote sparse {out_super} ({out_super.stat().st_size} bytes, chunks={len(chunks)})")


def patch_system_raw_for_ufs(src: Path, dst: Path) -> None:
    old = b"mount_all /fstab.tb371fc --late"
    new = b"mount_all /vendor/fstab0 --late"
    src, dst = src.resolve(), dst.resolve()
    with open_raw(src) as image:
        raw_size(image)
        matches = {}
        offset, carry = 0, b""
        while data := image.read(COPY_BUFFER_SIZE):
            window = carry + data
            for marker in (old, new):
                pos = window.find(marker)
                if pos >= 0:
                    if matches or window.find(marker, pos + 1) >= 0:
                        raise RuntimeError(f"Multiple fstab markers in {src}; refusing ambiguous patch")
                    matches[marker] = offset - len(carry) + pos
            carry = window[-(len(old) - 1):]
            offset += len(data)
    if not matches:
        raise RuntimeError(f"Could not find a UFS fstab marker in {src}")

    def replace_marker(image_path):
        if old in matches:
            with image_path.open("r+b") as image:
                image.seek(matches[old])
                if image.read(len(old)) != old:
                    raise OSError(f"Fstab marker changed while reading {image_path}")
                image.seek(matches[old])
                image.write(new)

    if src == dst:
        replace_marker(dst)
    else:
        reject_alias(dst, src)
        with staged_output(dst) as temporary:
            shutil.copyfile(src, temporary)
            replace_marker(temporary)

    if old in matches:
        print(f"Patched {dst} at offset {matches[old]}: {old.decode()} -> {new.decode()}")
    else:
        print(f"{dst} already patched for /vendor/fstab0")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system-raw", type=Path, required=True)
    ap.add_argument("--system-ufs-out", type=Path, required=True)
    ap.add_argument("--vendor-raw", type=Path, required=True)
    ap.add_argument("--super-out", type=Path, required=True)
    ap.add_argument("--vbmeta-out", type=Path, required=True)
    args = ap.parse_args()

    try:
        reject_alias(args.system_ufs_out, args.vendor_raw)
        reject_alias(args.super_out, args.system_raw, args.system_ufs_out, args.vendor_raw)
        reject_alias(args.vbmeta_out, args.system_raw, args.system_ufs_out, args.vendor_raw, args.super_out)
        for output in (args.system_ufs_out, args.super_out, args.vbmeta_out):
            if not output.parent.is_dir() or (output.exists() and not output.is_file()):
                raise ValueError(f"Expected an output file in an existing directory: {output}")
        with open_raw(args.system_raw) as system, open_raw(args.vendor_raw) as vendor:
            partition_layout(system, vendor)
        patch_system_raw_for_ufs(args.system_raw, args.system_ufs_out)
        make_super_sparse(args.system_ufs_out, args.vendor_raw, args.super_out)
        make_disabled_vbmeta(args.vbmeta_out)
    except (OSError, ValueError, RuntimeError) as error:
        ap.exit(1, f"{ap.prog}: {error}\n")


if __name__ == "__main__":
    main()
