#!/usr/bin/env python3
"""Run both probes from host on the unlocked TB371FC test build only."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ABIS = ("aarch64-linux-android", "armv7a-linux-androideabi")


def run(adb, *args):
    return subprocess.check_output([adb, "-s", "<DEVICE-SERIAL>", *args], timeout=20,
                                   text=True).strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("adb")
    p.add_argument("binaries", type=Path)
    args = p.parse_args()
    adb = args.adb
    run(adb, "shell", 'set -eu; test "$(getprop ro.product.device)" = tb371fc; '
        'test "$(getprop ro.boot.slot_suffix)" = _a; test "$(id -u)" = 0; '
        'test "$(getprop sys.boot_completed)" = 1; test "$(getprop sys.use_memfd)" = true')
    start = run(adb, "shell", "cat /proc/sys/kernel/random/boot_id")
    print(start, run(adb, "shell", "uname -r"))
    for abi in ABIS:
        local = args.binaries / abi
        digest = hashlib.sha256(local.read_bytes()).hexdigest()
        target = "/dev/tb371fc-mem-" + digest[:16]
        run(adb, "shell", "test ! -e " + target)
        run(adb, "push", str(local), target)
        try:
            if run(adb, "shell", "sha256sum " + target).split()[0] != digest:
                raise ValueError("probe readback mismatch")
            print(digest, run(adb, "shell", f"chmod 700 {target} && timeout 8 {target}"))
        finally:
            run(adb, "shell", "rm " + target)
    if run(adb, "shell", "cat /proc/sys/kernel/random/boot_id") != start:
        raise RuntimeError("boot changed")


if __name__ == "__main__":
    main()
