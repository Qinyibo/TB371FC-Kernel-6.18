#!/usr/bin/env python3
"""Replace files in a gzip-compressed newc initramfs without reordering entries."""

import argparse
import gzip
from pathlib import Path


HEADER_SIZE = 110
ALIGNMENT = 4


def align(value):
    return (value + ALIGNMENT - 1) & ~(ALIGNMENT - 1)


def parse_replacement(value):
    archive_name, separator, source_name = value.partition("=")
    if not separator or not archive_name or not source_name:
        raise argparse.ArgumentTypeError("use ARCHIVE_PATH=SOURCE_PATH")
    return archive_name.encode(), Path(source_name)


def replace_entries(archive, replacements):
    output = bytearray()
    replaced = set()
    offset = 0

    while offset + HEADER_SIZE <= len(archive):
        header = bytearray(archive[offset : offset + HEADER_SIZE])
        magic = header[:6]
        if magic not in (b"070701", b"070702"):
            raise ValueError(f"unsupported cpio header at offset {offset}")

        file_size = int(header[54:62], 16)
        name_size = int(header[94:102], 16)
        name_start = offset + HEADER_SIZE
        data_start = align(name_start + name_size)
        data_end = data_start + file_size
        record_end = align(data_end)
        if name_size < 1 or record_end > len(archive):
            raise ValueError(f"invalid cpio entry at offset {offset}")

        raw_name = archive[name_start : name_start + name_size]
        if raw_name[-1:] != b"\0":
            raise ValueError(f"unterminated cpio name at offset {offset}")
        name = raw_name[:-1]
        if name == b"TRAILER!!!":
            output.extend(archive[offset:])
            break

        replacement = replacements.get(name)
        if replacement is None:
            output.extend(archive[offset:record_end])
        else:
            if name in replaced:
                raise ValueError(f"duplicate archive entry {name.decode(errors='replace')}")
            contents = replacement.read_bytes()
            header[54:62] = f"{len(contents):08x}".encode()
            if magic == b"070702":
                header[102:110] = f"{sum(contents) & 0xffffffff:08x}".encode()

            output.extend(header)
            output.extend(raw_name)
            output.extend(b"\0" * (data_start - (name_start + name_size)))
            output.extend(contents)
            output.extend(b"\0" * (align(len(output)) - len(output)))
            replaced.add(name)

        offset = record_end
    else:
        raise ValueError("cpio trailer was not found")

    missing = set(replacements) - replaced
    if missing:
        names = ", ".join(name.decode(errors="replace") for name in sorted(missing))
        raise ValueError(f"archive entries were not found: {names}")

    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--replace", required=True, action="append", type=parse_replacement
    )
    args = parser.parse_args()

    replacements = {}
    for archive_name, source_path in args.replace:
        if archive_name in replacements:
            parser.error(f"duplicate replacement for {archive_name.decode()}")
        replacements[archive_name] = source_path

    compressed = args.input.read_bytes()
    archive = gzip.decompress(compressed)
    rewritten = replace_entries(archive, replacements)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(rewritten, compresslevel=9, mtime=0))
    print(
        f"Replaced {len(replacements)} files in {args.output} "
        f"({len(compressed)} -> {args.output.stat().st_size} bytes compressed)"
    )


if __name__ == "__main__":
    main()
