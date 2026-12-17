#!/usr/bin/env python3
"""Load the matching PM8150 RTC module before handing off to Android."""

import argparse
import gzip
from pathlib import Path
import subprocess
import sys


HANDOFF = 'printf \'<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC kernel_pid=%s\\n\' "$$" > /dev/kmsg\n'
LOAD_RTC = """if "$bb" insmod /bin/rtc-pm8xxx.ko 2>/dev/kmsg; then
    sd_report 'PM8150 RTC module loaded before Android handoff'
else
    sd_report 'WARN: PM8150 RTC module load failed'
fi
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("module", type=Path)
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with gzip.open(args.base, "rb") as archive:
        init = subprocess.check_output(
            ["cpio", "--quiet", "-i", "--to-stdout", "init"], input=archive.read()
        ).decode("utf-8")
    if init.count(HANDOFF) != 1 or "/bin/rtc-pm8xxx.ko" in init:
        raise SystemExit("Expected one Android handoff and no RTC module loader")

    args.out.mkdir()
    init_path = args.out / "init"
    init_path.write_text(init.replace(HANDOFF, LOAD_RTC + HANDOFF, 1))
    subprocess.run(["sh", "-n", init_path], check=True)
    repack = Path(__file__).with_name("repack-initramfs.py")
    subprocess.run([
        sys.executable, repack, args.base, args.gen_init_cpio, args.out / "initramfs.cpio.gz",
        "--replace", f"init={init_path}", "--replace", f"bin/rtc-pm8xxx.ko={args.module}",
    ], check=True)


if __name__ == "__main__":
    main()
