#!/usr/bin/env python3
"""Apply and verify the ColorOS mount overlay against the frozen boot DTB."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from prepare import BASE_BOOT, digest

PROPERTIES = ("dev", "type", "mnt_flags", "fsmgr_flags")
FSTAB = "/firmware/android/fstab"


def boot_dtb(path):
    with path.open("rb") as stream:
        header = stream.read(4096)
        if len(header) != 4096 or header[:8] != b"ANDROID!":
            raise ValueError("missing Android boot header")
        kernel, ramdisk, second, page, version = (
            struct.unpack_from("<I", header, offset)[0] for offset in (8, 16, 24, 36, 40))
        recovery = struct.unpack_from("<I", header, 1632)[0]
        dtb_size = struct.unpack_from("<I", header, 1648)[0]
        if version != 2 or page != 4096 or recovery or second or not 40 <= dtb_size <= 2 << 20:
            raise ValueError("unexpected TB371FC boot header or DTB size")
        stream.seek(page + sum((size + page - 1) // page * page for size in (kernel, ramdisk)))
        dtb = stream.read(dtb_size)
    if len(dtb) != dtb_size or struct.unpack_from(">II", dtb) != (0xD00DFEED, dtb_size):
        raise ValueError("invalid base DTB")
    return dtb


def read_fstab(path, source, getter):
    nodes = subprocess.check_output([getter, "-l", source, path], text=True).split()
    result = {}
    for node in nodes:
        result[node] = tuple(subprocess.check_output(
            [getter, "-t", "s", source, f"{path}/{node}", key], text=True).strip()
                             for key in PROPERTIES)
    return result


def expected_rows(fstab):
    expected = {}
    for line in fstab.read_text().splitlines():
        block, mount, fs, options, flags = line.split()
        key = mount.lstrip("/")
        if key in expected or not key or "/" in key:
            raise ValueError(f"invalid or duplicate mount point {mount}")
        expected[key] = (block, fs, options, flags)
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot", type=Path, required=True, help="frozen LOS V3 boot_a.img")
    parser.add_argument("--plan", type=Path, required=True, help="directory from plan-ufs.py")
    parser.add_argument("--dtc-bin", type=Path, required=True, help="directory with dtc, fdtoverlay and fdtget")
    parser.add_argument("--out", type=Path, required=True, help="a new directory")
    args = parser.parse_args()
    plan = json.loads((args.plan / "UFS-PLAN.json").read_text())
    boot_sha = digest(args.boot)
    if boot_sha != BASE_BOOT or plan["base_boot_sha256"] != BASE_BOOT:
        raise ValueError("wrong frozen boot input")
    for name in ("fstab.tb371fc", "ufs-mounts-overlay.dts"):
        if digest(args.plan / name) != plan["files"][name]:
            raise ValueError(f"mount plan hash mismatch for {name}")
    if args.out.exists() or args.out.is_symlink():
        raise FileExistsError(f"output already exists: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tools = [args.dtc_bin.resolve() / name for name in ("dtc", "fdtoverlay", "fdtget")]
    dtc, overlay, getter = tools
    with tempfile.TemporaryDirectory(prefix=".ufs-dtb-", dir=args.out.parent) as temporary:
        work = Path(temporary)
        base = work / "base.dtb"
        base.write_bytes(boot_dtb(args.boot))
        compiled = work / "mounts.dtbo"
        stage = work / "validated"
        stage.mkdir()
        candidate = stage / "board-ufs.dtb"
        subprocess.run([dtc, "-q", "-@", "-I", "dts", "-O", "dtb", "-o", compiled,
                        args.plan / "ufs-mounts-overlay.dts"], check=True)
        subprocess.run([overlay, "-i", base, "-o", candidate, compiled], check=True)
        before = read_fstab(FSTAB, base, getter)
        after = read_fstab(FSTAB, candidate, getter)
        expected = expected_rows(args.plan / "fstab.tb371fc")
        if after != expected or set(before) != {"system", "vendor", "misc", "metadata"}:
            raise ValueError("fstab in compiled DTB does not agree with the ramdisk fstab plan")
        for node, prop in (("/", "compatible"), ("/firmware/android/vbmeta", "parts")):
            old, new = (subprocess.check_output([getter, "-t", "s", blob, node, prop])
                        for blob in (base, candidate))
            if old != new:
                raise ValueError(f"unexpected change to {node}/{prop}")
        with (stage / "DTB-REPORT.json").open("x") as stream:
            json.dump({"status": "BUILD_ONLY", "flashable": False, "base_boot_sha256": boot_sha,
                       "base_dtb_sha256": hashlib.sha256(base.read_bytes()).hexdigest(),
                       "board_dtb_sha256": digest(candidate),
                       "fstab_before": before, "fstab_after": after}, stream, indent=2)
            stream.write("\n")
        stage.rename(args.out)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
