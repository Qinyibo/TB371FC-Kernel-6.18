#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify or extract pinned TB371FC inputs from local, unpacked partitions."""
import argparse
from hashlib import file_digest
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

BOARD = Path(__file__).resolve().parents[1]


def pins(manifest, pattern, count):
    entries = {}
    for line_no, line in enumerate(manifest.read_text().splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError(f"{manifest}:{line_no}: invalid pin")
        name = match["path"]
        if name in entries or any(part in ("", ".", "..") for part in name.split("/")):
            raise ValueError(f"{manifest}:{line_no}: duplicate or invalid path {name}")
        entries[name] = match["digest"]
    if len(entries) != count:
        raise ValueError(f"{manifest}: expected {count} inputs, got {len(entries)}")
    return entries


def process(root, manifest, output):
    for name, digest in manifest.items():
        source = root / name
        if source.resolve(strict=True) != source or not source.is_file():
            raise ValueError(f"expected a regular file without symlinks: {source}")
        target = source
        if output is not None:
            target = output / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        with target.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            raise ValueError(f"{source}: expected {digest}, got {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ramdisk", type=Path, help="unpacked boot ramdisk root")
    parser.add_argument("vendor", type=Path, help="physical vendor filesystem root")
    parser.add_argument("--output", type=Path, help="new directory outside both inputs")
    args = parser.parse_args()
    ramdisk = args.ramdisk.resolve(strict=True)
    vendor = args.vendor.resolve(strict=True)
    firmware = pins(BOARD / "migration/first-stage/firmware.sha256",
                    r"(?P<digest>[a-f0-9]{64})  (?P<path>lib/firmware/[^|]+)", 55)
    blobs = pins(BOARD / "proprietary-files.txt",
                 r"vendor/(?P<path>[^|]+)\|(?P<digest>[a-f0-9]{64})", 128)
    if args.output is None:
        process(ramdisk, firmware, None)
        process(vendor, blobs, None)
    else:
        dst = args.output.parent.resolve(strict=True) / args.output.name
        if dst.exists() or dst.is_symlink() or any(
            dst.is_relative_to(root) for root in (ramdisk, vendor, BOARD)
        ):
            parser.error("choose a new directory outside the input and device trees")
        with TemporaryDirectory(dir=dst.parent) as tmp:
            stage = Path(tmp) / "inputs"
            process(ramdisk, firmware, stage / "ramdisk")
            process(vendor, blobs, stage / "vendor")
            stage.rename(dst)
    print(f"Verified {len(firmware)} ramdisk files and {len(blobs)} vendor files")


if __name__ == "__main__":
    main()
