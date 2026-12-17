#!/usr/bin/env python3
"""Repack the ACK SD boot to stream images or stage vendor once over USB NBD."""

import argparse
import gzip
import hashlib
from pathlib import Path
import subprocess
import sys


TOOLS = Path(__file__).resolve().parent
NCM_GADGET = (TOOLS.parents[1] / "host-work/session-helpers/2026-11-28-codex"
              / "los23-local/los23-ncm-gadget.sh")
NCM_DETACH = NCM_GADGET.with_name("los23-ncm-detach.sh")
STORAGE_CASE = """        system|vendor)
            image=$sd_payload/$name.raw
            if [ "$name" = vendor ]; then image=$sd_payload/vendor-graphics-v2.raw; fi
            sd_verify_host_sample "$image" "$name" ||
                abort_transfer "SD identity samples did not match $name"
            continue
            ;;
"""
SD_LOOPS = """sd_report_health all-images-verified
"$bb" losetup -r /dev/loop0 "$sd_payload/system.raw" || abort_transfer 'SD system loop failed'
"$bb" losetup -r /dev/loop1 "$sd_payload/vendor-graphics-v2.raw" || abort_transfer 'SD vendor loop failed'
"""


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise SystemExit(f"Expected one base init anchor: {before.strip()}")
    return text.replace(before, after, 1)


def nbd_commands(images, manifest, vendor_only):
    expected = {name: digest for digest, name in (
        row.split() for row in manifest.read_text().splitlines()
    )}
    commands = []
    exports = [(1, "vendor.raw")] if vendor_only else list(enumerate(("system.raw", "vendor.raw")))
    for index, name in exports:
        image = images / name
        size = image.stat().st_size
        with image.open("rb") as source:
            sample = hashlib.sha256(source.read(4096)).hexdigest()
            source.seek(0)
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if not size or size % 4096 or expected.get(name) != digest:
            raise SystemExit(f"Unexpected size or SHA-256 for {image}")
        commands.append(f"attach_nbd {index} {3717 + index} {size} {sample}\n")
        if vendor_only:
            commands.append(f"stage_vendor {digest}\n")
        else:
            commands.append(f'"$bb" losetup -r /dev/loop{index} /dev/nbd{index} '
                            f"|| abort_transfer 'nbd{index} loop setup failed'\n")
    return "".join(commands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="combined touch and WLAN initramfs.cpio.gz")
    parser.add_argument("kernel_out", type=Path)
    parser.add_argument("images", type=Path, help="directory holding system.raw and vendor.raw")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path, help="new output directory")
    parser.add_argument("--return-after", type=int, help="diagnostic return timer in seconds")
    parser.add_argument("--stage-vendor", action="store_true",
                        help="copy only vendor to RAM and leave system on read-only SD")
    args = parser.parse_args()
    if args.return_after is not None and args.return_after <= 0:
        parser.error("--return-after must be positive")

    if "CONFIG_BLK_DEV_NBD=m" not in (args.kernel_out / ".config").read_text().splitlines():
        raise SystemExit("Expected the same kernel's modular NBD configuration")
    commands = nbd_commands(args.images, args.manifest, args.stage_vendor)
    with gzip.open(args.base, "rb") as archive:
        init = subprocess.check_output(
            ["cpio", "--quiet", "-i", "--to-stdout", "init"], input=archive.read()
        ).decode("utf-8")

    gadget_bind = 'write_attribute "$gadget/UDC" "${udc##*/}"\n'
    init = replace_once(init, gadget_bind, NCM_GADGET.read_text() + gadget_bind)
    if args.stage_vendor:
        system_case = STORAGE_CASE.replace("system|vendor", "system").replace(
            '            if [ "$name" = vendor ]; then image=$sd_payload/vendor-graphics-v2.raw; fi\n', "")
        init = replace_once(init, STORAGE_CASE, system_case + '        vendor) continue ;;\n')
        commands += '"$bb" losetup -r /dev/loop0 "$sd_payload/system.raw" || abort_transfer \'SD system loop failed\'\n'
        # Keep the same descriptor class and protocol as the validated SD boot.
        detach = replace_once(NCM_DETACH.read_text(), '"$gadget/bDeviceClass" 0x02\n',
                              '"$gadget/bDeviceClass" 0xef\n')
        commands += replace_once(detach, '"$gadget/bDeviceProtocol" 0\n',
                                 '"$gadget/bDeviceProtocol" 0x01\n')
        storage_message = "data and vendor staged in RAM, system SD loop read-only"
    else:
        init = replace_once(init, STORAGE_CASE, '        system|vendor) continue ;;\n')
        storage_message = "data verified, system/vendor NBD loops read-only"
    init = replace_once(init, SD_LOOPS, (TOOLS / "attach-nbd.sh").read_text() + """
sd_report_health data-verified
"$bb" insmod /bin/nbd.ko nbds_max=2 max_part=0 2>/dev/kmsg ||
    abort_transfer 'Could not load the matching read-only NBD driver'
start_nbd_network
""" + commands + '"$bb" kill "$nbd_ns_pid" 2>/dev/null || :\n')
    init = replace_once(init, "# System and vendor stay on read-only SD. Data is expanded into disposable RAM.\n",
                        "# Keep the SD card read-only. Stage and check load targets below.\n")
    init = replace_once(init, "all three images verified, system/vendor SD loops read-only",
                        storage_message)
    if args.return_after is not None:
        init = replace_once(init, '    "$bb" sleep 2700\n    /bin/tb371fc-reboot\n',
                            f'    "$bb" sleep {args.return_after}\n'
                            '    log "NBD diagnostic return timer elapsed"\n'
                            '    /bin/tb371fc-reboot\n')

    args.out.mkdir()
    script = args.out / "init"
    script.write_text(init)
    subprocess.run(["sh", "-n", script], check=True)
    module = args.out / "nbd.ko"
    subprocess.run(["llvm-strip", "--strip-debug", "-o", module,
                    args.kernel_out / "drivers/block/nbd.ko"], check=True)
    attach = args.out / "tb371fc-nbd-attach"
    subprocess.run(["aarch64-linux-gnu-gcc", "-static", "-s", "-O2", "-Wall", "-Wextra",
                    "-Werror", TOOLS / "nbd-attach.c", "-o", attach], check=True)
    subprocess.run([sys.executable, TOOLS / "repack-initramfs.py", args.base,
                    args.kernel_out / "usr/gen_init_cpio", args.out / "initramfs.cpio.gz",
                    "--replace", f"init={script}", "--replace", f"bin/nbd.ko={module}",
                    "--add-executable", f"bin/tb371fc-nbd-attach={attach}"], check=True)


if __name__ == "__main__":
    main()
