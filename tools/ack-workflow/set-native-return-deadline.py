#!/usr/bin/env python3
"""Replace the two return timers in the verified ACK Android initramfs with one."""

import argparse
import gzip
import hashlib
from pathlib import Path
import re
import subprocess
import sys


GUARD = "bin/tb371fc-android-guard"
RETAINED_GUARD_HASH = "7b45d5aed7da3cd387947e230e03093d5a7c4d73dbcab521f3bdf34b746abb19"
SHELL_TIMER = re.compile(
    r'^\(\n    "\$bb" sleep [0-9]+\n'
    r'    (?:(?:IFS=|log ")[^\n]+\n    ){0,2}/bin/tb371fc-reboot\n\) &\n',
    re.MULTILINE,
)


def entry(archive, name):
    return subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", name], input=archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="verified initramfs.cpio.gz")
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("out", type=Path, help="new output directory")
    parser.add_argument("--return-at", type=int, required=True, help="seconds since second-stage boot")
    args = parser.parse_args()
    if not 0 < args.return_at <= 2**31 - 1:
        parser.error("--return-at must be a positive 32-bit signed integer")

    with gzip.open(args.base, "rb") as src:
        archive = src.read()
    if hashlib.sha256(entry(archive, GUARD)).hexdigest() != RETAINED_GUARD_HASH:
        raise SystemExit("Unrecognized guard binary")
    init = entry(archive, "init").decode("utf-8")
    if len(SHELL_TIMER.findall(init)) != 1 or "/bin/tb371fc-android-guard relay &\n" not in init:
        raise SystemExit("Expected one shell return timer and the verified relay launch")

    args.out.mkdir()
    init_file = args.out / "init"
    init_file.write_text(SHELL_TIMER.sub("", init))
    subprocess.run(["sh", "-n", init_file], check=True)
    tools = Path(__file__).resolve().parent
    guard_file = args.out / "tb371fc-android-guard"
    subprocess.run([
        "aarch64-linux-gnu-gcc", "-static", "-s", "-O2", "-Wall", "-Wextra", "-Werror",
        f"-DTB371FC_RETURN_AT={args.return_at}", tools / "android-guard.c", "-o", guard_file,
    ], check=True)
    subprocess.run([
        sys.executable, tools / "repack-initramfs.py", args.base, args.gen_init_cpio,
        args.out / "initramfs.cpio.gz", "--replace", f"init={init_file}",
        "--replace", f"{GUARD}={guard_file}",
    ], check=True)


if __name__ == "__main__":
    main()
