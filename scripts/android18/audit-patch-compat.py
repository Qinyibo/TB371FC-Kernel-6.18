#!/usr/bin/env python3
"""Check whether the TB371FC patch set applies to an ACK source tree.

Usage:
    python3 scripts/android18/audit-patch-compat.py /path/to/ack-7.3-android18

By default the 16 patches under patches/ack-61865 are checked, one by one,
with `git apply --check` against a clean source tree.  Use --all to also
check the kernel/display/platform/touch/peripherals patch groups.

Note: patches are developed incrementally.  A patch that fails standalone
may still apply after its prerequisite patch (for example
patches/touch/0001 adds drivers/input/touchscreen/nt36523/ used by 0005).
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GROUP = ROOT / "patches/ack-61865"
EXTRA_GROUPS = [
    ROOT / "patches/kernel",
    ROOT / "patches/display",
    ROOT / "patches/platform",
    ROOT / "patches/touch",
    ROOT / "patches/peripherals",
]


def check_patch(kernel: Path, patch: Path):
    result = subprocess.run(
        ["git", "-C", str(kernel), "apply", "--check", "-v", str(patch)],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        return True, []
    files = []
    for line in result.stderr.splitlines():
        line = line.strip()
        if line.startswith("error: patch failed: "):
            files.append(line[len("error: patch failed: "):].rsplit(":", 1)[0])
        elif line.startswith("error: ") and any(
                suffix in line for suffix in (": No such file", ": already exists", ": does not exist")):
            files.append(line[len("error: "):].split(": ", 1)[0])
        elif line.startswith("error: corrupt patch"):
            files.append("<malformed patch>")
    return False, sorted(set(files))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kernel", type=Path, help="clean ACK source tree")
    parser.add_argument("--all", action="store_true", help="also check kernel/display/platform/touch/peripherals groups")
    args = parser.parse_args()

    kernel = args.kernel.resolve()
    if not (kernel / "Makefile").is_file():
        parser.error(f"{kernel} does not look like a kernel source tree")

    head = subprocess.check_output(["git", "-C", str(kernel), "rev-parse", "HEAD"], text=True).strip()
    print(f"kernel HEAD: {head}")

    groups = [DEFAULT_GROUP] + (EXTRA_GROUPS if args.all else [])
    total = 0
    failed = 0
    for group in groups:
        patches = sorted(group.glob("*.patch"))
        print(f"\n== {group.relative_to(ROOT)} ({len(patches)} patches)")
        for patch in patches:
            total += 1
            ok, files = check_patch(kernel, patch)
            if ok:
                print(f"OK    {patch.name}")
            else:
                failed += 1
                detail = ",".join(files) if files else "unknown"
                print(f"FAIL  {patch.name}  files={detail}")

    print(f"\nsummary: {total - failed}/{total} apply cleanly")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
