#!/usr/bin/env python3
"""Verify the fixed ColorOS OTA input before any adaptation work."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zipfile
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def properties(raw: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in raw.decode("utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            result[key] = value
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--ota", type=Path)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text())
    ota = args.ota or Path(manifest["archive_path"])
    if not ota.is_file():
        raise SystemExit(f"OTA not found: {ota}")

    actual_sha = sha256(ota)
    if actual_sha != manifest["archive_sha256"]:
        raise SystemExit(
            f"OTA SHA-256 mismatch: expected {manifest['archive_sha256']}, got {actual_sha}"
        )

    with zipfile.ZipFile(ota) as archive:
        metadata = properties(archive.read("META-INF/com/android/metadata"))
        payload_info = archive.getinfo("payload.bin")
        with archive.open("payload.bin") as payload:
            header = payload.read(24)
        magic, major, metadata_size, signature_size = struct.unpack(">4sQQI", header)

    checks = {
        "version_name": metadata.get("version_name"),
        "android_version": metadata.get("android_version"),
        "ota_type": metadata.get("ota-type"),
        "source_device": metadata.get("pre-device"),
        "sdk": metadata.get("post-sdk-level"),
        "payload_size": payload_info.file_size,
        "payload_magic": magic.decode("ascii", errors="replace"),
        "payload_major": major,
        "payload_metadata_size": metadata_size,
        "payload_signature_size": signature_size,
    }
    expected = {
        "version_name": manifest["archive"].removesuffix(".zip"),
        "android_version": manifest["android_version"],
        "ota_type": manifest["ota_type"],
        "source_device": manifest["source_device"],
        "sdk": str(manifest["sdk"]),
        "payload_magic": "CrAU",
        "payload_major": 2,
    }
    for key, value in expected.items():
        if str(checks.get(key)) != str(value):
            raise SystemExit(f"{key} mismatch: expected {value!r}, got {checks.get(key)!r}")

    print(json.dumps({"ota": str(ota), "sha256": actual_sha, "checks": checks}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
