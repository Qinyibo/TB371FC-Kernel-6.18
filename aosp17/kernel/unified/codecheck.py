#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify all shipped module bytes, including modinfo, relocations and Build IDs."""
from pathlib import Path
import hashlib
import sys


def code_inventory(root):
    rows = []
    for path in sorted(root.rglob("*.ko")):
        if not path.is_file() or path.resolve() != path:
            raise ValueError(("non-regular module or symlink", path))
        with path.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        rows.append(f"{sha}  {path.relative_to(root)}")
    return rows


if __name__ == "__main__":
    expected = Path(__file__).with_name("code.sha256").read_text().splitlines()
    actual = code_inventory(Path(sys.argv[1]).resolve(strict=True))
    paths = sorted(f"{part}/{name}" for part, manifest in
                   (("boot", "boot.load"), ("vendor", "vendor.list"))
                   for name in Path(__file__).with_name(manifest).read_text().splitlines())
    if [line.split("  ", 1)[1] for line in expected] != paths or expected != actual:
        raise ValueError(("review full module changes", sorted(set(expected) ^ set(actual))))
    print("verified complete module inventory", len(actual))
