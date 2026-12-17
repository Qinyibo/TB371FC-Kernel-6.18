#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the compiled Qualcomm partition tables without opening any device."""
from hashlib import sha256
from pathlib import Path
import argparse
import re
import subprocess
from tempfile import TemporaryDirectory

# SHA-256 of the fixed-width, ordered C208 partition lists (not the libraries).
TABLES = {
    39: "daf522aba07a3a3c4ff8df009bbbe7e8704857387f60c8301ab9310215de3d6e",
    33: "092210b36ef6d04120cb7bd7e0919ee2622389c23762f6eed769e2ffe68a81bc",
}
WIDTH = 72


def check_tables(data, required):
    found = set()
    first = b"xbl".ljust(WIDTH, b"\0")
    for item in re.finditer(first, data):
        start = end = item.start()
        while end + WIDTH <= len(data) and re.fullmatch(
                rb"[a-zA-Z0-9_-]+\x00+", data[end:end + WIDTH]):
            if end != start and data.startswith(first, end):
                break
            end += WIDTH
        count = (end - start) // WIDTH
        if sha256(data[start:end]).hexdigest() != TABLES.get(count):
            raise ValueError(("unexpected GPT profile", hex(start), count))
        found.add(count)
        print(hex(start), count, "partition names match C208")
    if not required <= found:
        raise ValueError(("incomplete GPT profile", sorted(found)))


def verify(path):
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x01" or data[18:20] != b"\xb7\x00":
        raise ValueError("expected an AArch64 ELF64 little-endian executable")
    dynamic = subprocess.check_output(["readelf", "-dW", path], text=True)
    for name in ("libboot_control_qti.so", "librecovery_updater.so", "android.hardware.boot@1."):
        if name in dynamic:
            raise ValueError(f"still linked to {name}")
    phdr = subprocess.check_output(["readelf", "-lW", path], text=True)
    loads = [int(row.split()[-1], 16) for row in phdr.splitlines() if row.strip().startswith("LOAD ")]
    if not loads or min(loads) < 16384 or "INTERP" not in phdr:
        raise ValueError(("interpreter or PT_LOAD alignment", loads))
    print("AArch64 PT_LOAD", loads, "SHA256", sha256(data).hexdigest())
    # The static linker can discard the recovery updater's unused
    # prepare_boot_update() and its private copy of the shorter table.
    check_tables(data, {39})
    here = Path(__file__).resolve().parent
    with TemporaryDirectory() as build:
        probe = Path(build) / "profile"
        subprocess.run(["c++", "-std=c++17", "-Wall", "-Werror",
                        "-I", here / "caf/gpt-utils", here / "check-profile.cpp",
                        "-o", probe], check=True)
        print("Checking both source tables and GPT flags")
        check_tables(subprocess.check_output([probe]), TABLES.keys())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    verify(args.executable)
