#!/usr/bin/env python3
"""Fail closed on incompatible or diagnostic-only TB371FC audio packaging.

Usage: python check_tb371fc_audio_release.py staging-root audio-release.json
This verifies packaging only. It does not replace on-device acoustic validation.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

STUB = "2a561fee586392372a2f3fde272cd3f4319d65e897acbd2748751b1b36807d1a"
DIAGNOSTIC = "7f181ee783f2e2b535dfe6b62d5eafc9116c4b0feb6959af67ca82ffa5435592"
BAD_CONTENT = (
    b"Default audio HW HAL", b"TB371_Q6_BRIDGE", b"TB371FCQ6ZeroPr",
)
ARMS = {1: 40, 2: 183}

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def elf_abi(blob):
    if len(blob) < 20 or blob[:4] != b"\x7fELF" or blob[5] != 1:
        raise ValueError("expected little-endian ELF")
    c = blob[4]
    machine, = struct.unpack_from("<H", blob, 18)
    if ARMS.get(c) != machine:
        raise ValueError("unexpected ELF architecture")
    return c

def check(root, manifest):
    root = Path(root).resolve(strict=True)
    def read(entry):
        p = (root / entry["path"].lstrip("/")).resolve(strict=True)
        if not p.is_relative_to(root) or not p.is_file():
            raise ValueError("artifact outside staging tree")
        b = p.read_bytes()
        if digest(b) != entry["sha256"]:
            raise ValueError(f"manifest hash mismatch: {entry['path']}")
        return b
    service = read(manifest["service"])
    hal = read(manifest["hal"])
    abi = elf_abi(service)
    if elf_abi(hal) != abi:
        raise ValueError("the Android service cannot load a HAL of a different ELF class")
    if digest(hal) in {STUB, DIAGNOSTIC} or any(x in hal for x in BAD_CONTENT):
        raise ValueError("silent stub or diagnostic bridge in release")
    if manifest["transport"] == "hidl-legacy":
        suffix = "lib64" if abi == 2 else "lib"
        if not manifest["hal"]["path"].lstrip("/").startswith(f"vendor/{suffix}/hw/"):
            raise ValueError("legacy HAL staged outside its matching vendor ABI directory")
    elif manifest["transport"] != "aidl-native":
        raise ValueError("unknown audio HAL transport")
    for item in manifest["init_files"]:
        text = read(item)
        for line in text.splitlines():
            line = line.split(b"#", 1)[0].strip()
            hot = re.search(rb"\b(?:mount|bind|umount|nsenter)\b", line)
            test_hal = b"audio.primary." in line or b"q6dummy" in line
            if hot and test_hal:
                raise ValueError(f"runtime HAL mount/override in {item['path']}")
    return {"elf_bits": 64 if abi == 2 else 32, "packaging": "pass", "audible_verified": False}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("staging_root", type=Path)
    p.add_argument("manifest", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(check(a.staging_root, json.loads(a.manifest.read_text(encoding="utf-8")))))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(1, f"Blocked TB371FC audio release: {exc}\n")
