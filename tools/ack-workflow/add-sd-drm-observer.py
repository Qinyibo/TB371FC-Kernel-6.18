#!/usr/bin/env python3
"""Build a single-variable timer-shift control with read-only block logging."""

import argparse
import gzip
from pathlib import Path
import subprocess
import sys


OLD_TIMER = '    "$bb" sleep 2700\n    /bin/tb371fc-reboot\n'
NEW_TIMER = '''    "$bb" sleep 3300
    IFS=' ' read -r return_uptime _ < /proc/uptime
    log "automatic bootloader return starting at uptime $return_uptime"
    /bin/tb371fc-reboot
'''
HANDOFF = 'exec /bin/tb371fc-android-guard handoff 2>/dev/kmsg\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with gzip.open(args.base, "rb") as archive:
        init = subprocess.check_output(
            ["cpio", "--quiet", "-i", "--to-stdout", "init"], input=archive.read()
        ).decode("utf-8")
    if init.count(OLD_TIMER) != 1 or init.count(HANDOFF) != 1:
        raise SystemExit("Expected the verified SD init with its original return timer")
    init = init.replace(OLD_TIMER, NEW_TIMER, 1)
    init = init.replace(HANDOFF, "/bin/tb371fc-observe-sd-drm &\n" + HANDOFF, 1)
    args.out.mkdir()
    init_path = args.out / "init"
    init_path.write_text(init)
    tools = Path(__file__).resolve().parent
    sampler = tools / "observe-sd-drm.sh"
    for script in (init_path, sampler):
        subprocess.run(["sh", "-n", script], check=True)
    subprocess.run([
        sys.executable, tools / "repack-initramfs.py", args.base, args.gen_init_cpio,
        args.out / "initramfs.cpio.gz", "--replace", f"init={init_path}",
        "--add-executable", f"bin/tb371fc-observe-sd-drm={sampler}",
    ], check=True)


if __name__ == "__main__":
    main()
