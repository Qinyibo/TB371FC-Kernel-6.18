#!/usr/bin/env python3
"""Host-only verifier/exporter for one TB371FC A-slot logical partition.

This tool never contacts a device and contains no flash, repartition, fastboot,
or other write-to-hardware code.  It only reads staged archive files and,
when requested, publishes one new local raw file.
"""

import argparse
from bisect import bisect_right
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile

# Independently pinned by ufs-native-186-exact-rollback.txt.  These identities
# are deliberately NOT read from the archive's manifest.json.
PINNED = {
    "odm_a": (
        15138816,
        "eec06da5d0fbab6808028cc7341a495ed810de30b7f931db988ca664a9525a17",
    ),
    "product_a": (
        16777216,
        "81ac53e21ba52c106e5b487267bba97ebd68357138cd6de181ecef7f57930d39",
    ),
    "system_a": (
        9932111872,
        "257a138b48afb87e3cd46c19052d3e74901c85de0a1b086655d02ad86af522e7",
    ),
    "system_ext_a": (
        2013265920,
        "feb870fa253a52ee51e24ec4ea80155722277abb6e5943f971588d96c97e0735",
    ),
    "vendor_a": (
        899739648,
        "69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65",
    ),
}

PREFIX_SIZE = 2 << 20
PREFIX_SHA256 = "e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df"
EXPANDED_SIZE = 12884901888  # Also pinned in ufs-native-186-exact-rollback.txt.

LP_METADATA_OFFSET = 12288
LP_MAGIC = 0x414C5030
LP_MAJOR = 10
LP_MINOR = 2
LP_HEADER_SIZE = 256
LP_PARTITION_ENTRY_SIZE = 52
LP_EXTENT_ENTRY_SIZE = 24

SPARSE_MAGIC = 0xED26FF3A
SPARSE_MAJOR = 1
SPARSE_MINOR = 0
SPARSE_HEADER_SIZE = 28
SPARSE_CHUNK_HEADER_SIZE = 12
SPARSE_BLOCK_SIZE = 4096
SPARSE_CHUNK_RAW = 0xCAC1
SPARSE_CHUNK_DONT_CARE = 0xCAC3


def safe_part_basename(name):
    """Reject absolute paths, separators, drive/stream syntax, and dot names."""
    if not isinstance(name, str) or not name or name in (".", ".."):
        raise ValueError(f"Unsafe part file name: {name!r}")
    if any(char in name for char in ("/", "\\", "\0", ":")):
        raise ValueError(f"Unsafe part file name: {name!r}")
    path = Path(name)
    if path.is_absolute() or path.drive or path.name != name:
        raise ValueError(f"Unsafe part file name: {name!r}")
    return name


def require_int(value, label):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


class SparseParts:
    """The staged 32 MiB sparse-part archive and its validated raw ranges."""

    def __init__(self, archive_root):
        self.directory = Path(archive_root) / "super-parts-32m"
        manifest_path = self.directory / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        if not isinstance(manifest, dict) or "parts" not in manifest:
            raise ValueError("Parts manifest has no parts list")
        parts = manifest["parts"]
        expanded = require_int(manifest.get("expanded_size"), "expanded size")
        if not isinstance(parts, list) or not parts:
            raise ValueError("Parts manifest has an empty parts list")
        if expanded != EXPANDED_SIZE:
            raise ValueError(f"Unexpected expanded size: {expanded}")

        offsets = []
        cursor = 0
        for part in parts:
            if not isinstance(part, dict):
                raise ValueError("Invalid part entry")
            safe_part_basename(part.get("file"))
            start = require_int(part.get("start"), "part start")
            raw_bytes = require_int(part.get("raw_bytes"), "part raw size")
            size = require_int(part.get("size"), "part file size")
            if start != cursor:
                raise ValueError(
                    f"Parts are not contiguous at {part['file']}: "
                    f"expected start {cursor}, found {start}"
                )
            if raw_bytes <= 0 or size <= 0 or size < raw_bytes:
                raise ValueError(f"Invalid part extent sizes: {part['file']}")
            if start % 512 or raw_bytes % 512:
                raise ValueError(f"Unaligned part extent: {part['file']}")
            if start + raw_bytes > expanded:
                raise ValueError(f"Part extends past expanded size: {part['file']}")
            offsets.append(start)
            cursor = start + raw_bytes

        if cursor != expanded:
            raise ValueError(f"Parts cover {cursor} bytes, expected {expanded}")

        self.parts = parts
        self.offsets = offsets
        self.expanded = expanded

    def read_range(self, start, size):
        """Yield exactly the covered bytes for a logical super range."""
        if start < 0 or size < 0:
            raise ValueError("Invalid byte range")
        while size:
            index = bisect_right(self.offsets, start) - 1
            if index < 0:
                raise ValueError("Uncovered byte range")
            part = self.parts[index]
            relative = start - part["start"]
            remaining = min(size, part["raw_bytes"] - relative)
            if remaining <= 0:
                raise ValueError("Uncovered byte range")
            with (self.directory / part["file"]).open("rb") as source:
                raw = raw_span(source, part, self.expanded)
                source.seek(raw + relative)
                while remaining:
                    data = source.read(min(remaining, 1 << 20))
                    if not data:
                        raise ValueError(f"Truncated sparse part: {part['file']}")
                    yield data
                    remaining -= len(data)
                    start += len(data)
                    size -= len(data)

    def prefix(self):
        source_prefix = b"".join(self.read_range(0, PREFIX_SIZE))
        if len(source_prefix) != PREFIX_SIZE:
            raise ValueError("Source super prefix is truncated")
        return source_prefix


def raw_span(f, part, expanded):
    """Return the file offset of the raw chunk covering this part's extent."""
    header = f.read(SPARSE_HEADER_SIZE)
    if len(header) != SPARSE_HEADER_SIZE:
        raise ValueError(f"Truncated sparse header: {part['file']}")
    magic, major, minor, hsz, csz, bs, blocks, count, _crc = struct.unpack(
        "<I4H4I", header
    )
    if magic != SPARSE_MAGIC:
        raise ValueError(f"Unsupported sparse magic: {part['file']}")
    if (major, minor) != (SPARSE_MAJOR, SPARSE_MINOR):
        raise ValueError(
            f"Unsupported sparse version {major}.{minor}: {part['file']}"
        )
    if (hsz, csz, bs) != (
        SPARSE_HEADER_SIZE,
        SPARSE_CHUNK_HEADER_SIZE,
        SPARSE_BLOCK_SIZE,
    ):
        raise ValueError(f"Unsupported sparse geometry: {part['file']}")
    if blocks * bs != expanded:
        raise ValueError(f"Sparse block count mismatch: {part['file']}")

    cursor = 0
    raw = None
    for _ in range(count):
        chunk = f.read(csz)
        if len(chunk) != csz:
            raise ValueError(f"Truncated sparse chunk: {part['file']}")
        kind, _reserved, length, total = struct.unpack("<HHII", chunk)
        size = length * bs
        if size > expanded - cursor:
            raise ValueError(f"Sparse chunks exceed expanded size: {part['file']}")
        if kind == SPARSE_CHUNK_RAW and raw is None and total == csz + size:
            if (cursor, size) != (part["start"], part["raw_bytes"]):
                raise ValueError(f"Raw range mismatch: {part['file']}")
            raw = f.tell()
            f.seek(size, 1)
        elif not (kind == SPARSE_CHUNK_DONT_CARE and total == csz):
            raise ValueError(f"Unexpected sparse chunk: {part['file']}")
        cursor += size

    if (
        cursor != expanded
        or raw is None
        or f.tell() != part["size"]
        or os.fstat(f.fileno()).st_size != part["size"]
    ):
        raise ValueError(f"Truncated or incorrect sparse part: {part['file']}")
    return raw


def partition_extents(prefix, partition_name, expanded):
    """Read and checksum one liblp partition's extents from a super prefix."""
    if len(prefix) < LP_METADATA_OFFSET + 16:
        raise ValueError("Prefix is too short for logical metadata")
    magic, major, minor, length = struct.unpack_from(
        "<IHHI", prefix, LP_METADATA_OFFSET
    )
    if (magic, major, minor, length) != (
        LP_MAGIC,
        LP_MAJOR,
        LP_MINOR,
        LP_HEADER_SIZE,
    ):
        raise ValueError("Unexpected logical partition metadata")

    header_end = LP_METADATA_OFFSET + length
    if header_end > len(prefix):
        raise ValueError("Truncated logical metadata header")
    header = bytearray(prefix[LP_METADATA_OFFSET:header_end])
    claimed_header_hash = bytes(header[12:44])
    header[12:44] = bytes(32)
    table_size, = struct.unpack_from("<I", header, 44)

    table_end = header_end + table_size
    if table_end > len(prefix):
        raise ValueError("Truncated logical metadata tables")
    tables = prefix[header_end:table_end]
    if sha256(header).digest() != claimed_header_hash:
        raise ValueError("Unverified metadata header checksum")
    if sha256(tables).digest() != bytes(header[48:80]):
        raise ValueError("Unverified metadata tables checksum")

    poff, pcount, psize = struct.unpack_from("<III", header, 80)
    eoff, ecount, esize = struct.unpack_from("<III", header, 92)
    if (psize, esize) != (LP_PARTITION_ENTRY_SIZE, LP_EXTENT_ENTRY_SIZE):
        raise ValueError("Unexpected partition table entry size")
    if poff > len(tables) or pcount > (len(tables) - poff) // psize:
        raise ValueError("Partition table is out of bounds")
    if eoff > len(tables) or ecount > (len(tables) - eoff) // esize:
        raise ValueError("Extent table is out of bounds")

    wanted = partition_name.encode("ascii")
    for index in range(pcount):
        name, _attrs, first, count, _group = struct.unpack_from(
            "<36sIIII", tables, poff + index * psize
        )
        if name.rstrip(b"\0") == wanted:
            break
    else:
        raise ValueError(f"{partition_name} is missing from logical metadata")

    if count < 1 or first + count > ecount:
        raise ValueError(f"Invalid extent count for {partition_name}")

    extents = []
    previous_end = 0
    for index in range(first, first + count):
        sectors, kind, sector, disk = struct.unpack_from(
            "<QIQI", tables, eoff + index * esize
        )
        start = sector * 512
        size = sectors * 512
        if kind != 0 or disk != 0 or not size or start + size > expanded:
            raise ValueError(
                f"Expected nonempty linear extent inside super: {partition_name}"
            )
        if start < previous_end:
            raise ValueError(f"Overlapping or unsorted extents: {partition_name}")
        previous_end = start + size
        extents.append((start, size))
    return extents


def load_captured_prefix(path):
    with Path(path).open("rb") as source:
        prefix = source.read(PREFIX_SIZE + 1)
    if len(prefix) != PREFIX_SIZE:
        raise ValueError(f"Captured prefix is not exactly {PREFIX_SIZE} bytes")
    actual = sha256(prefix).hexdigest()
    if actual != PREFIX_SHA256:
        raise ValueError(f"Captured prefix SHA-256 mismatch: {actual}")
    return prefix


def consume(archive, extents, sink=None):
    digest = sha256()
    total = 0
    for start, size in extents:
        for block in archive.read_range(start, size):
            if sink is not None:
                sink.write(block)
            digest.update(block)
            total += len(block)
    return total, digest.hexdigest()


def verify(archive, extents, expected, target, sink=None):
    actual_size, actual_digest = consume(archive, extents, sink)
    if (actual_size, actual_digest) != expected:
        raise ValueError(
            f"{target}: emitted bytes mismatch: "
            f"{actual_size} bytes sha256={actual_digest}"
        )
    return actual_size, actual_digest


def ensure_output_available(target):
    if os.path.lexists(target):
        raise ValueError(f"Output already exists; refusing to overwrite: {target}")
    if not target.parent.is_dir():
        raise ValueError(f"Output directory does not exist: {target.parent}")


def publish(archive, extents, expected, target, output):
    fd, temp_name = tempfile.mkstemp(
        prefix=".export-ufs-logical-rollback-",
        suffix=".tmp",
        dir=str(output.parent),
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as sink:
            size, digest = verify(archive, extents, expected, target, sink)
            sink.flush()
            os.fsync(sink.fileno())
        try:
            os.link(temp_path, output)
        except FileExistsError:
            raise ValueError(
                f"Output appeared; refusing to overwrite: {output}"
            ) from None
        return size, digest
    finally:
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Host-only verify/export of one TB371FC A-slot logical partition "
            "from a staged sparse super archive. No device access, flashing, "
            "or repartitioning."
        ),
    )
    parser.add_argument(
        "archive_root",
        type=Path,
        help="directory containing super-parts-32m/",
    )
    parser.add_argument(
        "prefix",
        type=Path,
        help="original captured 2 MiB super prefix",
    )
    parser.add_argument(
        "partition",
        help="exact A-slot logical partition name",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="create this new raw file (omit for verify-only)",
    )
    args = parser.parse_args(argv)
    if args.partition not in PINNED:
        parser.error(
            f"unsupported partition {args.partition!r}; "
            f"allowed: {', '.join(PINNED)}"
        )
    return args


def run(args):
    target = args.partition
    expected = PINNED[target]
    if args.output is not None:
        ensure_output_available(args.output)

    live_prefix = load_captured_prefix(args.prefix)
    archive = SparseParts(args.archive_root)
    source_prefix = archive.prefix()

    source_extents = partition_extents(source_prefix, target, archive.expanded)
    live_extents = partition_extents(live_prefix, target, archive.expanded)
    if source_extents != live_extents:
        raise ValueError(f"{target}: source and live logical extents differ")

    if args.output is None:
        size, digest = verify(archive, source_extents, expected, target)
    else:
        size, digest = publish(
            archive, source_extents, expected, target, args.output
        )

    print(f"{target} {size} sha256={digest} live_extents_match=True", flush=True)
    if args.output is not None:
        print(f"published {args.output} ({size} bytes)", flush=True)


def main(argv=None):
    args = parse_args(argv)
    try:
        run(args)
    except (OSError, ValueError, KeyError, struct.error) as exc:
        raise SystemExit(f"error: {exc}") from None


if __name__ == "__main__":
    main()
