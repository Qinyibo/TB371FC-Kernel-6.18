#!/usr/bin/env python3
"""Validate actual mounted vendor file types against a new compiled policy."""
import argparse
from collections import defaultdict
import os
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor", type=Path, help="root of mounted vendor image")
    parser.add_argument("policy", type=Path, help="compiled target SELinux policy")
    parser.add_argument("--checkfc", default="checkfc")
    args = parser.parse_args()
    root = args.vendor.resolve(strict=True)
    if not (root / "etc/selinux/vendor_file_contexts").is_file():
        parser.error("expected a mounted vendor tree")
    groups = defaultdict(list)
    for directory, dirs, files in os.walk(root, onerror=raise_error):
        parent = Path(directory)
        if parent == root:
            record(groups, root, root)
        for name in dirs + files:
            record(groups, root, parent / name)

    incompatible = 0
    with tempfile.TemporaryDirectory() as tmp:
        contexts = Path(tmp) / "file_contexts"
        for label, paths in sorted(groups.items()):
            kind = label.split(":")[2]
            # checkfc validates contexts independently of the regex. Use
            # one real representative path per distinct on-disk label.
            path = min(paths, key=lambda s: (len(s), s))
            contexts.write_text(f"{re.escape(path)} {label}\n")
            result = subprocess.run([args.checkfc, args.policy, contexts],
                                    text=True, stderr=subprocess.PIPE)
            if result.returncode:
                if f"type {kind} is not defined" not in result.stderr:
                    raise RuntimeError(result.stderr)
                incompatible += len(paths)
                for path in sorted(paths):
                    print(f"UNDEFINED {kind} {path}")
            elif result.stderr:
                raise RuntimeError(result.stderr)
    print(f"entries={sum(map(len, groups.values()))} labels={len(groups)} "
          f"undefined_entries={incompatible}")
    if incompatible:
        raise SystemExit(1)


def record(groups, root, path):
    label = os.getxattr(path, "security.selinux", follow_symlinks=False)
    label = label.rstrip(b"\0").decode("ascii")
    if not re.fullmatch(r"u:object_r:(?!unlabeled:)[\w-]+:s0", label):
        raise ValueError(f"unexpected label on {path}: {label!r}")
    groups[label].append(str(Path("/vendor") / path.relative_to(root)))


def raise_error(error):
    raise error


if __name__ == "__main__":
    main()
