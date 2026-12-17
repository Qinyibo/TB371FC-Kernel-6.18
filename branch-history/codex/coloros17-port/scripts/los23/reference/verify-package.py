#!/usr/bin/env python3
"""Check a Lineage reference package without flashing a device."""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--expected-build-tree")
    args = parser.parse_args()
    package = args.package.resolve()
    required = ["boot_a.img", "dtbo_a.img", "vendor-ufs.raw", "SHA256SUMS"]
    for name in required:
        if not (package / name).is_file():
            raise SystemExit(f"missing package member: {name}")
    if (package / "recovery_a.img").exists():
        raise SystemExit("package must not contain recovery_a.img")
    rows = {}
    for row in (package / "SHA256SUMS").read_text().splitlines():
        digest, name = row.split(maxsplit=1)
        rows[name] = digest
    for name in required[:-1]:
        if rows.get(name) != sha256(package / name):
            raise SystemExit(f"package hash mismatch: {name}")
    metadata = package / "BUILD.json"
    if metadata.is_file():
        build = json.loads(metadata.read_text())
        if build.get("verification") == "DEVICE_VERIFIED":
            raise SystemExit("package metadata cannot claim device verification")
    provenance = package / "provenance.json"
    if args.expected_build_tree and provenance.is_file():
        data = json.loads(provenance.read_text())
        if data.get("tree") != args.expected_build_tree:
            raise SystemExit("package provenance tree does not match expected build tree")
    print(f"Verified Lineage reference package: {package}")


if __name__ == "__main__":
    main()
