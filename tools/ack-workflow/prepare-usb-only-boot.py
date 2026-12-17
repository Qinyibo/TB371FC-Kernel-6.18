#!/usr/bin/env python3
"""Stage the 170 Android payload over USB in RAM before switching to ADB."""

import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys


TOOLS = Path(__file__).resolve().parent
BLOCK = 4096
EROFS_MAGIC = b"\xe2\xe1\xf5\xe0"
START = "sd_open_card()\n"
END = "# Sourced into the diagnostic init after all three RAM images are verified.\n"
OLD_FSTAB = "/dev/block/loop0 /system ext4 ro,noload wait,first_stage_mount\n"
NEW_FSTAB = "/dev/block/loop0 /system erofs ro wait,first_stage_mount\n"
SD_DETACH = '"$bb" umount -l "$sd_mount" || abort_transfer \'SD mount detach failed\'\n'


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one base anchor {old.strip()!r}")
    return text.replace(old, new, 1)


def contents(archive, name):
    return subprocess.check_output(
        ["cpio", "--quiet", "-i", "--to-stdout", name], input=archive
    ).decode("utf-8")


def stage_inputs(args, raw_digest):
    for image in (args.system, args.vendor):
        with image.open("rb") as stream:
            stream.seek(1024)
            if stream.read(4) != EROFS_MAGIC or image.stat().st_size % BLOCK:
                raise ValueError(f"Expected a block-aligned EROFS image: {image}")

    digest = hashlib.sha256()
    raw_size = 0
    with gzip.open(args.data, "rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
            raw_size += len(chunk)
    if raw_digest != digest.hexdigest():
        raise ValueError("The gzip seed does not reproduce the base's verified raw data")

    images = args.out / "images"
    images.mkdir()
    gzip_size = args.data.stat().st_size
    commands = []
    manifest = []
    for index, (source, name) in enumerate((
        (args.system, "system.raw"), (args.vendor, "vendor.raw"), (args.data, "data.gz.nbd")
    )):
        dest = images / name
        shutil.copyfile(source, dest)
        if index == 2:
            with dest.open("r+b") as stream:
                stream.truncate((gzip_size + BLOCK - 1) // BLOCK * BLOCK)
        with dest.open("rb") as stream:
            sample = hashlib.sha256(stream.read(BLOCK)).hexdigest()
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        commands.append(
            f"stage_usb_image {index} {3717 + index} {dest.stat().st_size} "
            f"{sample} {digest} {name}\n"
        )
        manifest.append(f"{digest}  {name}\n")
    (args.out / "images.sha256").write_text("".join(manifest), encoding="ascii")
    return "".join(commands) + f"expand_usb_data {gzip_size} {raw_size} {raw_digest}\n"


def prepare(args):
    archive = gzip.decompress(args.base.read_bytes())
    init = contents(archive, "init")
    fstab = replace_once(contents(archive, "fstab.tb371fc"), OLD_FSTAB, NEW_FSTAB)
    image_list = [line.split() for line in contents(archive, "tb371fc-image-list").splitlines()]
    [raw_digest] = [digest for name, _, digest in image_list if name == "data"]

    if init.count(START) != 1 or init.count(END) != 1:
        raise ValueError("Expected the USB staging and CDC detach anchors from test 170")
    subprocess.run([
        "bash", TOOLS / "set-android-system-erofs.sh", args.board_dtb,
        args.out / "board.dtb",
    ], check=True)
    before, rest = init.split(START, 1)
    _, after = rest.split(END, 1)
    commands = stage_inputs(args, raw_digest)
    attach = (TOOLS / "attach-nbd.sh").read_text().split("\nstage_vendor()", 1)[0]
    staging = (TOOLS / "stage-usb-only.sh").read_text()
    if args.stream_system:
        staging += "\n" + (TOOLS / "stream-usb-system.sh").read_text()
        commands = replace_once(commands, "stage_usb_image 0 3717 ", "stage_usb_system 0 3717 ")
    init = before + attach + "\n" + staging + """
"$bb" mount -t tmpfs -o size=4600m,mode=0700 tmpfs /tb371fc-images ||
    abort_transfer 'USB data RAM mount failed'
"$bb" insmod /bin/nbd.ko nbds_max=3 max_part=0 2>/dev/kmsg ||
    abort_transfer 'Could not load the matching read-only NBD driver'
start_nbd_network
""" + commands + """
"$bb" losetup -r /dev/loop0 /tb371fc-images/system.raw ||
    abort_transfer 'USB RAM system loop failed'
"$bb" losetup -r /dev/loop1 /tb371fc-images/vendor.raw ||
    abort_transfer 'USB RAM vendor loop failed'
for loop in loop0 loop1; do
    read -r ro < "/sys/class/block/$loop/ro" &&
        [ "$ro" = 1 ] || abort_transfer "USB RAM loop is writable: $loop"
done
""" + END + after
    init = replace_once(init, SD_DETACH, "")
    init = replace_once(init, "data and vendor staged in RAM, system SD loop read-only",
                        "system/vendor/data staged in RAM over USB")
    new_init = args.out / "init"
    new_fstab = args.out / "fstab.tb371fc"
    new_init.write_text(init, encoding="utf-8")
    new_fstab.write_text(fstab, encoding="utf-8")
    subprocess.run(["sh", "-n", new_init], check=True)
    subprocess.run([
        sys.executable, TOOLS / "repack-initramfs.py", args.base, args.gen_init_cpio,
        args.out / "initramfs.cpio.gz", "--replace", f"init={new_init}",
        "--replace", f"fstab.tb371fc={new_fstab}",
    ], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("system", type=Path)
    parser.add_argument("vendor", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--board-dtb", type=Path, required=True,
                        help="base DTB from test 170; the corrected DTB is written beside the initramfs")
    parser.add_argument("--stream-system", action="store_true",
                        help="hash system during transfer to RAM")
    args = parser.parse_args()
    args.out.mkdir()
    prepare(args)


if __name__ == "__main__":
    main()
