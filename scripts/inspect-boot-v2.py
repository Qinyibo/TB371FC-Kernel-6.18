#!/usr/bin/env python3
"""Report structural and digest evidence from Android boot image header v2."""

import hashlib
import json
import os
import struct
import sys

HEADER_SIZE = 1660
CHUNK_SIZE = 1024 * 1024


def align(value, page_size):
    return ((value + page_size - 1) // page_size) * page_size


def sha256_range(fileobj, offset, size):
    fileobj.seek(offset)
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        chunk = fileobj.read(min(CHUNK_SIZE, remaining))
        if not chunk:
            raise ValueError("unexpected end of file while hashing")
        digest.update(chunk)
        remaining -= len(chunk)
    return digest.hexdigest()


def inspect_image(path):
    name = os.path.basename(path)
    try:
        fileobj = open(path, "rb")
    except OSError as exc:
        raise ValueError(f"{name}: cannot open file: {exc.strerror or exc}") from None

    with fileobj:
        file_size = os.fstat(fileobj.fileno()).st_size
        if file_size < HEADER_SIZE:
            raise ValueError(
                f"{name}: truncated boot image: {file_size} bytes, "
                f"need at least {HEADER_SIZE}"
            )

        header = fileobj.read(HEADER_SIZE)
        if len(header) != HEADER_SIZE:
            raise ValueError(f"{name}: truncated boot image header")

        if header[0:8] != b"ANDROID!":
            raise ValueError(f"{name}: invalid magic, expected ANDROID!")

        kernel_size = struct.unpack_from("<I", header, 8)[0]
        ramdisk_size = struct.unpack_from("<I", header, 16)[0]
        second_size = struct.unpack_from("<I", header, 24)[0]
        page_size = struct.unpack_from("<I", header, 36)[0]
        header_version = struct.unpack_from("<I", header, 40)[0]
        os_version = struct.unpack_from("<I", header, 44)[0]
        recovery_dtbo_size = struct.unpack_from("<I", header, 1632)[0]
        recovery_dtbo_offset = struct.unpack_from("<Q", header, 1636)[0]
        declared_header_size = struct.unpack_from("<I", header, 1644)[0]
        dtb_size = struct.unpack_from("<I", header, 1648)[0]

        if header_version != 2:
            raise ValueError(
                f"{name}: unsupported boot header version {header_version}; "
                "require v2"
            )
        if declared_header_size != HEADER_SIZE:
            raise ValueError(
                f"{name}: invalid v2 header size {declared_header_size}; "
                f"expected {HEADER_SIZE}"
            )
        if page_size < 2048 or page_size & (page_size - 1):
            raise ValueError(
                f"{name}: invalid page size {page_size}; "
                "must be at least 2048 and a power of two"
            )
        if file_size < page_size:
            raise ValueError(
                f"{name}: truncated boot image: {file_size} bytes, "
                f"header page needs {page_size}"
            )

        kernel_offset = page_size
        ramdisk_offset = kernel_offset + align(kernel_size, page_size)
        second_offset = ramdisk_offset + align(ramdisk_size, page_size)
        expected_recovery_offset = second_offset + align(second_size, page_size)
        dtb_offset = expected_recovery_offset + align(recovery_dtbo_size, page_size)

        for label, offset, size in (
            ("kernel", kernel_offset, kernel_size),
            ("ramdisk", ramdisk_offset, ramdisk_size),
            ("second stage", second_offset, second_size),
            ("recovery DTBO", recovery_dtbo_offset, recovery_dtbo_size),
            ("DTB", dtb_offset, dtb_size),
        ):
            if size and (offset > file_size or size > file_size - offset):
                raise ValueError(
                    f"{name}: {label} extends past end of image "
                    f"(offset {offset}, size {size}, file size {file_size})"
                )

        expected_offset = expected_recovery_offset if recovery_dtbo_size else 0
        if recovery_dtbo_offset != expected_offset:
            raise ValueError(
                f"{name}: invalid recovery DTBO offset {recovery_dtbo_offset}; "
                f"expected {expected_offset}"
            )

        record = {
            "file": name,
            "file_size": file_size,
            "header_version": header_version,
            "page_size": page_size,
        }
        if os_version >> 11:
            record["os_version"] = ".".join(str((os_version >> shift) & 127) for shift in (25, 18, 11))
        record["sha256"] = sha256_range(fileobj, 0, file_size)
        record["kernel_size"] = kernel_size
        record["kernel_sha256"] = sha256_range(fileobj, kernel_offset, kernel_size)
        record["ramdisk_size"] = ramdisk_size
        record["ramdisk_sha256"] = sha256_range(fileobj, ramdisk_offset, ramdisk_size)
        record["dtb_size"] = dtb_size
        record["dtb_sha256"] = sha256_range(fileobj, dtb_offset, dtb_size)
        if second_size:
            record["second_size"] = second_size
            record["second_sha256"] = sha256_range(fileobj, second_offset, second_size)
        if recovery_dtbo_size:
            record["recovery_dtbo_size"] = recovery_dtbo_size
            record["recovery_dtbo_sha256"] = sha256_range(
                fileobj, recovery_dtbo_offset, recovery_dtbo_size
            )
        return record


def main(argv):
    if len(argv) < 2:
        print(f"usage: {os.path.basename(argv[0])} INPUT [INPUT ...]", file=sys.stderr)
        return 2

    records = []
    for path in argv[1:]:
        try:
            records.append(inspect_image(path))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    sys.stdout.write(json.dumps(records, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
