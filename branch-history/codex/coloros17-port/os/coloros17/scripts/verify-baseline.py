#!/usr/bin/env python3
"""Verify the TB371FC baseline files used by the ColorOS adapter."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED = {
    "init.tb371fc.audio.rc": "10fe9d19890cd81bdddc8599f6e7a422d07f75926cd22e1f2120bb11ce3d92c5",
    "init.tb371fc.video.rc": "2dad52838b796e28c2571f5210350e307ddb43a321cc78a915f194c7b0c1a5bc",
    "init.tb371fc.camera.rc": "73f7e7f4cdcc2f196c58ef93f81b26a6bac5a20d667d1888c8151b270b91105f",
    "init.tb371fc.power.rc": "f16657320b9044fedcc584ac6557adf87e83f217fc9886a436c2e6b416f19923",
    "init.tb371fc.usb.rc": "a00acb4eef330012af2837d69c5d7350d9381cf5db81e36ec3c06ac7f41e51cc",
    "init.tb371fc.fingerprint.rc": "8fc2619656bb43f5a7ebe7131ad0599cb364dce099bff05e8fe32b39819184f1",
    "init.tb371fc.adsp.rc": "e879cf1de278bdf52af102317a8e27042ef09110015fa1ab455e65ffff17db6e",
}
FSTAB_SHA256 = "b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--target-manifest", type=Path, required=True)
    args = parser.parse_args()

    init_dir = args.artifacts / "compare/init"
    checks = {}
    for name, expected in EXPECTED.items():
        path = init_dir / name
        if not path.is_file():
            raise SystemExit(f"missing baseline input: {path}")
        actual = digest(path)
        if actual != expected:
            raise SystemExit(f"hash mismatch for {name}: {actual}")
        checks[name] = actual

    fstab = args.artifacts / "compare/fstab0"
    if not fstab.is_file():
        raise SystemExit(f"missing baseline fstab: {fstab}")
    fstab_digest = digest(fstab)
    if fstab_digest != FSTAB_SHA256:
        raise SystemExit(f"hash mismatch for fstab0: {fstab_digest}")

    manifest = json.loads(args.target_manifest.read_text())
    if manifest.get("status") != "BUILD_ONLY" or manifest.get("device_verified") is not False:
        raise SystemExit("target manifest must remain BUILD_ONLY with device_verified=false")

    print(json.dumps({"init": checks, "fstab0": fstab_digest, "target_status": manifest["status"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
