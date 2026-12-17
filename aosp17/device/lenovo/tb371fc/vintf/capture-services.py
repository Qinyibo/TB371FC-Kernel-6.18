#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read service registries from one already booted tablet. No service starts."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--adb", default="adb")
    ap.add_argument("--serial", required=True)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    args.output.mkdir()

    def capture(name, command):
        run = subprocess.run([args.adb, "-s", args.serial, "shell", command],
                             capture_output=True, timeout=30)
        (args.output / (name + ".stdout")).write_bytes(run.stdout)
        (args.output / (name + ".stderr")).write_bytes(run.stderr)
        print(name, run.returncode, len(run.stdout), len(run.stderr))
        run.check_returncode()
        if run.stderr or not run.stdout.strip():
            raise ValueError(f"inspect {name} before using this capture")
        return run.stdout.splitlines()

    stamp = "cat /proc/sys/kernel/random/boot_id && cat /proc/uptime && getprop sys.boot_completed"
    start = capture("start", stamp)
    capture("hidl", "lshal list -i -p -S --neat")
    capture("binder", "service list")
    capture("init", 'getprop | grep -E "^\\[init.svc\\."')
    end = capture("end", stamp)
    if start[0] != end[0] or start[2] != b"1" or end[2] != b"1":
        raise ValueError("not a single completed boot")


if __name__ == "__main__":
    main()
