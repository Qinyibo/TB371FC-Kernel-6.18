"""Compare the board's sysfs labeling plan to live, physical sysfs paths."""
import argparse
import collections
from pathlib import Path
import re
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial")
    parser.add_argument("--adb", default="adb")
    args = parser.parse_args()

    def shell(cmd):
        return subprocess.run([args.adb, "-s", args.serial, "shell", "-T", cmd],
                              text=True, stdout=subprocess.PIPE, check=True,
                              timeout=20).stdout.strip()

    if shell("getprop ro.product.device").lower() != "tb371fc":
        sys.exit("unexpected board")
    if shell("getprop ro.serialno") != args.serial:
        sys.exit("serial mismatch")
    boot = shell("cat /proc/sys/kernel/random/boot_id")
    if not boot or shell("getprop sys.boot_completed") != "1":
        sys.exit("requires completed boot")

    policy = Path(__file__).resolve().parents[1] / "sepolicy/vendor/genfs_contexts"
    expected = {}
    for line in policy.read_text().splitlines():
        fields = line.partition("#")[0].split()
        if not fields or fields[:2] != ["genfscon", "sysfs"]:
            continue
        _, _, path, label = fields
        if not re.fullmatch(r"/devices/[a-zA-Z0-9_./:@-]+", path) or path in expected:
            sys.exit(f"invalid or duplicate sysfs path: {path}")
        expected[path] = label
    if not expected:
        sys.exit("no sysfs rules")
    paths = " ".join("/sys" + path for path in expected)
    lines = shell(f"""set -eu
for path in {paths}; do
    test -f "$path"
    real=$(readlink -f "$path")
    test "$real" = "$path"
    ls -Zd "$path"
done""").splitlines()
    if shell("cat /proc/sys/kernel/random/boot_id") != boot:
        sys.exit("boot changed during audit")

    changes = collections.Counter()
    for line in lines:
        label, path = line.split()
        if not path.startswith("/sys/devices/"):
            sys.exit(f"unexpected path: {path}")
        want = expected.pop(path[4:])
        if label != want:
            changes[label, want] += 1
            print(f"{path} {label} -> {want}")
    if expected:
        sys.exit(f"missing paths: {sorted(expected)}")
    print(f"physical paths={len(lines)} label mismatches={sum(changes.values())}")
    if changes:
        sys.exit(1)


if __name__ == "__main__":
    main()
