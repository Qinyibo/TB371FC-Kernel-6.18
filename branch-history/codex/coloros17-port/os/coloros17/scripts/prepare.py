#!/usr/bin/env python3
"""Verify the frozen inputs and reconstruct selected audit images from the full OTA."""

import argparse
import bz2
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
PORT = ROOT / "os/coloros17"
SYSTEM = ("system", "system_ext", "product")
REFERENCE = ("vendor", "vendor_boot", "odm", "my_product", "boot", "init_boot",
             "dtbo", "vendor_dlkm", "system_dlkm", "vbmeta", "vbmeta_system", "vbmeta_vendor")
BASE_COMMIT = "8d1048f934b67d7813bf84a1c35d8fa4834c338e"
BASE_BOOT = "afe7fb4c97182e870608505c50de4f235a921d1889ce349b3508594d12ae4f92"
BASE_VENDOR = "86c55471485775d8957a97780a1cc33ea883ab39cb21928e80771133a468222c"


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError("truncated payload")
    return data


def varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            break
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128 and value < (1 << 64):
            return value, pos
    raise ValueError("invalid protobuf varint")


def message(data):
    fields = {}
    pos = 0
    while pos < len(data):
        key, pos = varint(data, pos)
        field, wire = divmod(key, 8)
        if field == 0:
            raise ValueError("invalid protobuf field 0")
        if wire == 0:
            value, pos = varint(data, pos)
        else:
            if wire == 2:
                size, pos = varint(data, pos)
            elif wire in (1, 5):
                size = {1: 8, 5: 4}[wire]
            else:
                raise ValueError("unsupported protobuf wire type")
            if pos + size > len(data):
                raise ValueError("truncated protobuf field")
            value = data[pos:pos + size]
            pos += size
        fields.setdefault(field, []).append(value)
    return fields


def one(fields, field, default=None):
    values = fields.get(field, [default])
    if len(values) != 1:
        raise ValueError(f"repeated singular protobuf field {field}")
    return values[0]


def payload_metadata(stream, info):
    # ZIP_STORED allows direct random access without an 8 GiB payload.bin copy.
    if info.compress_type != zipfile.ZIP_STORED or info.flag_bits & 1:
        raise ValueError("requires an unencrypted stored payload.bin")
    stream.seek(info.header_offset)
    header = read_exact(stream, 30)
    name_size, extra_size = struct.unpack_from("<HH", header, 26)
    if header[:4] != b"PK\x03\x04" or read_exact(stream, name_size) != b"payload.bin":
        raise ValueError("invalid ZIP local header for payload.bin")
    start = stream.seek(extra_size, 1)
    magic, major, metadata_size, signature_size = struct.unpack(">4sQQI", read_exact(stream, 24))
    data_start = start + 24 + metadata_size + signature_size
    payload_end = start + info.file_size
    if magic != b"CrAU" or major != 2 or not 0 < metadata_size <= 32 << 20 or data_start > payload_end:
        raise ValueError("invalid CrAU v2 metadata")
    manifest = message(read_exact(stream, metadata_size))
    partitions = {}
    for entry in manifest.get(13, []):
        fields = message(entry)
        name = one(fields, 1).decode()
        if not re.fullmatch(r"[a-z0-9_]+", name) or name in partitions:
            raise ValueError(f"unexpected payload partition name {name!r}")
        new = message(one(fields, 7, b""))
        size, sha = one(new, 1), one(new, 2, b"").hex()
        if not isinstance(size, int) or size <= 0 or len(sha) != 64:
            raise ValueError(f"missing size/hash for {name}")
        partitions[name] = (size, sha, fields)

    dynamic = message(one(manifest, 15, b""))
    groups = []
    for value in dynamic.get(1, []):
        group = message(value)
        groups.append({"name": one(group, 1).decode(), "maximum_size": one(group, 2),
                       "partitions": [member.decode() for member in group.get(3, [])]})
    layout = {"minor": one(manifest, 12, 0), "block_size": one(manifest, 3, 4096),
              "dynamic_groups": groups, "snapshot_enabled": bool(one(dynamic, 2, 0)),
              "snapshot_compression_enabled": bool(one(dynamic, 3, 0))}
    return partitions, layout, data_start, payload_end


def decode(kind, blob, size):
    if kind == 0:
        return blob
    decoder = bz2.BZ2Decompressor() if kind == 1 else lzma.LZMADecompressor(memlimit=64 << 20)
    data = decoder.decompress(blob, max_length=size + 1)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("invalid compressed operation")
    return data


def reconstruct(src, target, partition, block, start, end):
    size, sha, fields = partition
    if 6 in fields or block != 4096 or size % block:
        raise ValueError("requires a full OTA and aligned 4 KiB blocks")
    with tempfile.TemporaryDirectory(prefix=".payload-", dir=target.parent) as temp:
        staged = Path(temp) / target.name
        with staged.open("wb") as dst:
            dst.truncate(size)
            ranges = []
            for raw in fields.get(8, []):
                op = message(raw)
                kind = one(op, 1, 0)
                if kind not in (0, 1, 6, 8) or 4 in op or 9 in op:
                    raise ValueError(f"unsupported operation {kind} for {target.name}")
                extents = [message(value) for value in op.get(6, [])]
                extents = [(one(e, 1, 0) * block, one(e, 2, 0) * block) for e in extents]
                total = sum(length for _, length in extents)
                if not 0 < total <= 64 << 20 or any(n <= 0 or off + n > size for off, n in extents):
                    raise ValueError(f"invalid destination extent in {target.name}")
                if kind == 6:
                    if one(op, 3, 0):
                        raise ValueError("ZERO operation contains data")
                    ranges.extend((off, off + n) for off, n in extents)
                    continue
                offset, length = start + one(op, 2, 0), one(op, 3, 0)
                if not 0 < length <= 64 << 20 or offset + length > end:
                    raise ValueError("invalid operation data bounds")
                src.seek(offset)
                blob = read_exact(src, length)
                if hashlib.sha256(blob).digest() != one(op, 8):
                    raise ValueError("operation SHA-256 mismatch")
                data = decode(kind, blob, total)
                if len(data) != total:
                    raise ValueError("operation size mismatch")
                pos = 0
                for offset, length in extents:
                    ranges.append((offset, offset + length))
                    dst.seek(offset)
                    dst.write(data[pos:pos + length])
                    pos += length
            cursor = 0
            for begin, stop in sorted(ranges):
                if begin != cursor:
                    raise ValueError("uncovered or overlapping destination extents")
                cursor = stop
            if cursor != size:
                raise ValueError("incomplete partition")
        if digest(staged) != sha:
            raise ValueError(f"partition SHA-256 mismatch for {target.name}")
        # Publishing by link keeps the existing cache intact if another run wins.
        os.link(staged, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ota", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, help="read-only directory of existing partition images")
    parser.add_argument("--partitions", nargs="+", choices=SYSTEM + REFERENCE, default=SYSTEM)
    args = parser.parse_args()
    manifest_path = PORT / "manifest/target-ota.json"
    manifest = json.loads(manifest_path.read_text())
    tag = manifest["tb371fc_base_tag"]
    commit = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--verify",
                                      f"refs/tags/{tag}^{{commit}}"], text=True).strip()
    if commit != BASE_COMMIT:
        raise ValueError(f"frozen base tag resolves to {commit}, expected {BASE_COMMIT}")
    bundle_sha, _ = (ROOT / "docs/resources/los-v3.sha256").read_text().split()
    if digest(args.bundle) != bundle_sha:
        raise ValueError("Full V3 SHA-256 mismatch")
    ota = json.loads(subprocess.check_output(
        [sys.executable, PORT / "scripts/verify-inputs.py", "--manifest", manifest_path,
         "--ota", args.ota], text=True))
    args.out.mkdir(parents=True, exist_ok=True)
    report = args.out / "INPUTS.json"
    if report.exists():
        raise FileExistsError(f"{report} already exists")
    selected = {}
    with zipfile.ZipFile(args.ota) as archive, args.ota.open("rb") as src:
        partitions, layout, start, end = payload_metadata(src, archive.getinfo("payload.bin"))
        for name in dict.fromkeys(args.partitions):
            spec = partitions[name]
            image = args.out / "partitions" / f"{name}.img"
            external = args.cache / image.name if args.cache else image
            cached = external if external.is_file() else image
            if cached.is_file():
                if cached.stat().st_size != spec[0] or digest(cached) != spec[1]:
                    raise ValueError(f"bad cache image {cached}")
                image = cached
            else:
                image.parent.mkdir(parents=True, exist_ok=True)
                reconstruct(src, image, spec, layout["block_size"], start, end)
            selected[name] = {"path": str(image.resolve()), "size": spec[0], "sha256": spec[1],
                              "role": "userspace_input" if name in SYSTEM else "donor_reference"}
            print(f"Verified {name} {spec[1]}", flush=True)
    with report.open("x") as stream:
        json.dump({"status": "BUILD_ONLY", "ota": ota, "base_commit": commit,
                   "bundle_sha256": bundle_sha, "payload_layout": layout,
                   "payload_partitions": {name: {"size": spec[0], "sha256": spec[1]}
                                          for name, spec in partitions.items()},
                   "images": selected}, stream, indent=2)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, EOFError, lzma.LZMAError, zipfile.BadZipFile,
            subprocess.CalledProcessError) as error:
        sys.exit(str(error))
