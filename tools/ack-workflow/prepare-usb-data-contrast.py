#!/usr/bin/env python3
"""Replace only the data seed in a verified USB-only second-stage ramdisk."""

import argparse
import gzip
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys


TOOLS = Path(__file__).resolve().parent
BLOCK_SIZE = 4096
EXT4_MAGIC_OFFSET = 1024 + 56
STAGE = re.compile(
    r"^stage_usb_image ([0-2]) (371[7-9]) (\d+) ([0-9a-f]{64}) "
    r"([0-9a-f]{64}) (\S+)$", re.MULTILINE
)
EXPAND = re.compile(r"^expand_usb_data (\d+) (\d+) ([0-9a-f]{64})$", re.MULTILINE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="USB-only initramfs.cpio.gz")
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("data", type=Path, help="smaller, checked ext4 seed compressed with gzip")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()

    archive = gzip.decompress(args.base.read_bytes())

    def read_member(name):
        return subprocess.check_output(
            ["cpio", "--quiet", "-i", "--to-stdout", name], input=archive
        ).decode("utf-8")

    init = read_member("init")
    image_list = read_member("tb371fc-image-list")
    stages = list(STAGE.finditer(init))
    expected = [("0", "3717", "system.raw"), ("1", "3718", "vendor.raw"),
                ("2", "3719", "data.gz.nbd")]
    if [(m[1], m[2], m[6]) for m in stages] != expected:
        parser.error("base does not describe the three expected USB exports")
    expansions = list(EXPAND.finditer(init))
    if len(expansions) != 1:
        parser.error("base does not describe one data expansion")
    [expand] = expansions
    old_list_item = f"data {expand[1]} {expand[3]}"
    if image_list.splitlines().count(old_list_item) != 1:
        parser.error("base data manifest disagrees with init")

    args.out.mkdir()
    padded = args.out / "data.gz.nbd"
    shutil.copyfile(args.data, padded)
    size = padded.stat().st_size
    raw = hashlib.sha256()
    with gzip.open(padded, "rb") as stream:
        start = stream.read(BLOCK_SIZE)
        if start[EXT4_MAGIC_OFFSET:EXT4_MAGIC_OFFSET + 2] != b"\x53\xef":
            parser.error("expected an ext4 superblock in the data seed")
        raw_size = len(start)
        raw.update(start)
        while chunk := stream.read(1024 * 1024):
            raw_size += len(chunk)
            if raw_size >= int(expand[2]):
                parser.error("comparison seed must be smaller than the base")
            raw.update(chunk)
    if raw_size >= int(expand[2]) or raw_size % BLOCK_SIZE:
        parser.error("expected a smaller block-aligned ext4 seed")

    padded_size = (size + BLOCK_SIZE - 1) // BLOCK_SIZE * BLOCK_SIZE
    with padded.open("r+b") as stream:
        stream.truncate(padded_size)
        sample = hashlib.sha256(stream.read(BLOCK_SIZE)).hexdigest()
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()

    init = init.replace(stages[-1][0],
                        f"stage_usb_image 2 3719 {padded_size} {sample} {digest} data.gz.nbd", 1)
    init = init.replace(expand[0], f"expand_usb_data {size} {raw_size} {raw.hexdigest()}", 1)
    image_list = image_list.replace(old_list_item, f"data {size} {raw.hexdigest()}", 1)
    (args.out / "init").write_text(init, encoding="utf-8")
    (args.out / "tb371fc-image-list").write_text(image_list, encoding="utf-8")
    (args.out / "images.sha256").write_text(
        "".join(f"{stage[5]}  {stage[6]}\n" for stage in stages[:2])
        + f"{digest}  data.gz.nbd\n", encoding="ascii"
    )
    subprocess.run(["sh", "-n", args.out / "init"], check=True)
    subprocess.run([
        sys.executable, TOOLS / "repack-initramfs.py", args.base, args.gen_init_cpio,
        args.out / "initramfs.cpio.gz", "--replace", f"init={args.out / 'init'}",
        "--replace", f"tb371fc-image-list={args.out / 'tb371fc-image-list'}",
    ], check=True)


if __name__ == "__main__":
    main()
