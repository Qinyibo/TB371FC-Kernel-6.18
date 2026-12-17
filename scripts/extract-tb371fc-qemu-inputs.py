#!/usr/bin/env python3
"""Extract and verify a diagnostic carrier's second-stage QEMU inputs."""

import argparse
import gzip
import hashlib
from pathlib import Path
import runpy

INPUTS = {"Image", "board.dtb", "initramfs.cpio.gz", "cmdline"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carrier", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    scripts = Path(__file__).resolve().parent
    inspect_image = runpy.run_path(str(scripts / "inspect-boot-v2.py"))["inspect_image"]
    newc_entries = runpy.run_path(str(scripts / "repack-tb371fc-kexec-ram.py"))["newc_entries"]
    metadata = inspect_image(args.carrier)
    page_size = metadata["page_size"]
    offset = page_size + (metadata["kernel_size"] + page_size - 1) // page_size * page_size
    with args.carrier.open("rb") as carrier:
        carrier.seek(offset)
        ramdisk = carrier.read(metadata["ramdisk_size"])
    archive = gzip.decompress(ramdisk)

    names = {b"payload/" + name.encode() for name in INPUTS | {"SHA256SUMS"}}
    files = {}
    for name, _, start, size, _ in newc_entries(archive):
        if name in names:
            key = name.decode().split("/")[1]
            if key in files:
                raise ValueError(f"Duplicate second-stage file: {key}")
            files[key] = archive[start:start + size]

    if files.keys() != INPUTS | {"SHA256SUMS"}:
        raise ValueError("Incomplete second-stage payload")
    sums = {}
    for line in files["SHA256SUMS"].decode().splitlines():
        checksum, name = line.split()
        if name in sums:
            raise ValueError(f"Duplicate second-stage checksum: {name}")
        sums[name] = checksum
    if sums.keys() != INPUTS:
        raise ValueError("Unexpected second-stage checksum list")
    for name, checksum in sums.items():
        if hashlib.sha256(files[name]).hexdigest() != checksum:
            raise ValueError(f"Checksum mismatch: {name}")

    args.output.mkdir()
    for name, data in files.items():
        (args.output / name).write_bytes(data)


if __name__ == "__main__":
    main()
