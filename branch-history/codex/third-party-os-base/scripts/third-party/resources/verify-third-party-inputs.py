#!/usr/bin/env python3
"""Verify tree-out media and QS inputs used by the Lineage reference layer."""

import argparse
import hashlib
import struct
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_venus(directory):
    data = (directory / "venus.mdt").read_bytes()
    if data[:7] != b"\x7fELF\x01\x01\x01":
        raise ValueError("venus.mdt is not ELF32 little-endian")
    offset = struct.unpack_from("<I", data, 28)[0]
    size, count = struct.unpack_from("<HH", data, 42)
    if size != 32 or offset + size * count > len(data):
        raise ValueError("venus.mdt program header table is truncated")
    loadable = []
    for index in range(count):
        kind, start, _, _, file_size, mem_size, flags, _ = struct.unpack_from(
            "<8I", data, offset + size * index
        )
        if not file_size:
            continue
        segment = directory / f"venus.b{index:02d}"
        if not segment.is_file() or segment.stat().st_size != file_size:
            raise ValueError(f"missing or wrong-size {segment.name}: expected {file_size}")
        if kind == 1 and (flags & (7 << 24)) != (2 << 24) and file_size > mem_size:
            raise ValueError(f"{segment.name} exceeds its memory segment")
        if kind == 1 and start + file_size > len(data):
            loadable.append(segment.name)
    expected = {f"venus.b{index:02d}" for index in range(2, 11)} | {"venus.b19"}
    if set(loadable) != expected:
        raise ValueError(f"unexpected Venus segments: {sorted(loadable)}")
    if data != (directory / "venus.b00").read_bytes() + (directory / "venus.b01").read_bytes():
        raise ValueError("venus.mdt does not match b00+b01")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = root / "docs/resources/third-party-inputs.sha256"
    for row in manifest.read_text().splitlines():
        expected, name = row.split(maxsplit=1)
        path = root / name
        if not path.is_file() or digest(path) != expected:
            raise SystemExit(f"SHA-256 mismatch or missing input: {name}")
    check_venus(root / "private-blobs/firmware/qcom/sm8250")
    required = [
        root / "tools/audio/qs/qs_audio_hw.c",
        root / "tools/audio/qs/qs_pcm.c",
        root / "tools/audio/qs/tb371fc_firstcard_listen.c",
        root / "tools/ack-workflow/ufs-native-281/audio-r2/ack618-q6afe-tdm-controls.patch",
        root / "android/c2-v4l2/Android.bp",
    ]
    missing = [str(path.relative_to(root)) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("Missing tree-out source inputs: " + ", ".join(missing))
    print("Verified Venus split firmware, QS firmware, Q6AFE patch, QS HAL, and Codec2 sources")


if __name__ == "__main__":
    main()
