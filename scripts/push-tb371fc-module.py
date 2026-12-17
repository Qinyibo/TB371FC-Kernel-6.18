#!/usr/bin/env python3
"""Stage an exact build-manifest module over the TB371FC RAM-only CDC channel."""

import argparse
import base64
import hashlib
from pathlib import Path, PurePosixPath
import re
import struct
import time

END = b"TB371FC REPLY END"
MAX_SIZE = 8 * 1024**2


def identify(path, manifest):
    name = path.name
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,91}\.ko", name):
        raise ValueError("Expected an uncompressed kernel module with a safe filename")
    if not 0 < path.stat().st_size <= MAX_SIZE:
        raise ValueError("Module exceeds the RAM staging limit")
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01" or len(data) < 64 or struct.unpack_from("<HH", data, 16) != (1, 183):
        raise ValueError("Expected a little-endian AArch64 relocatable ELF module")
    release_fields = re.findall(rb"\x00vermagic=([a-zA-Z0-9_.+-]+)(?=[ \x00])", data)
    if len(release_fields) != 1:
        raise ValueError("The ELF module must contain exactly one kernel release")
    digest = hashlib.sha256(data).hexdigest()
    valid = 0
    for line in manifest.read_text().splitlines():
        if re.fullmatch(r"[0-9a-f]{64} [ *].+", line) and line[:64] == digest:
            valid += PurePosixPath(line[66:]).name == name
    if valid != 1:
        raise ValueError("The M2 build manifest must contain the exact module SHA-256 and name")
    return data, digest, release_fields[0].decode("ascii")


def command(port, line, expected, timeout=10):
    port.write(line.encode("ascii") + b"\n")
    deadline = time.monotonic() + timeout
    received = bytearray()
    while time.monotonic() < deadline:
        received.extend(port.read(4096))
        if len(received) > 2 * 1024**2:
            raise RuntimeError("Diagnostic reply exceeds the protocol limit")
        if END in received:
            if expected in received:
                return
            raise RuntimeError(received.decode("utf-8", errors="replace").strip())
    raise TimeoutError(f"CDC reply timed out waiting for {expected.decode()}")


def upload(port, name, data, digest, release, load):
    command(port, "keepalive", b"TB371FC OK keepalive", timeout=30)
    command(port, f"module-begin {name} {len(data)} {digest} {release}", b"TB371FC OK module")
    for offset in range(0, len(data), 3072):
        packet = base64.b64encode(data[offset:offset + 3072]).decode("ascii")
        command(port, f"module-data {packet}", b"TB371FC OK module")
    command(port, "module-seal", b"TB371FC OK module")
    if load:
        command(port, f"module-load {name}", b"TB371FC OK module", timeout=40)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--port", required=True)
    parser.add_argument("--load", action="store_true", help="Insert the verified module after staging")
    args = parser.parse_args()
    data, digest, release = identify(args.module, args.manifest)

    import serial
    from serial.tools import list_ports

    endpoints = [p for p in list_ports.comports() if p.device == args.port and p.vid == 0x1d6b
                 and p.pid == 0x0104 and p.serial_number in ("TB371FC-LINUX618-DIAG", "", None)]
    if len(endpoints) != 1:
        raise RuntimeError("Cannot verify the TB371FC Stage-2 CDC endpoint")
    with serial.Serial(args.port, 115200, timeout=0.1, write_timeout=2) as port:
        upload(port, args.module.name, data, digest, release, args.load)
    print(f"{'Loaded' if args.load else 'Staged'} {args.module.name} for {release}. SHA-256 {digest}")


if __name__ == "__main__":
    main()
