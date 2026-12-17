#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read C208-style running kernel inputs over an existing authorized ADB transport."""
import argparse
import gzip
import hashlib
from pathlib import Path
import struct
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("serial")
    p.add_argument("out", type=Path)
    p.add_argument("--adb", default="adb")
    a = p.parse_args()

    def read(cmd):
        return subprocess.check_output([a.adb, "-s", a.serial, "exec-out", cmd], timeout=20)

    def identity():
        return read("cat /proc/sys/kernel/random/boot_id; getprop ro.boot.slot_suffix; "
                    "getprop sys.boot_completed").splitlines()

    initial = identity()
    if len(initial) != 3 or initial[1:] != [b"_a", b"1"]:
        raise SystemExit("Expected a fully booted Android slot A")
    conf = gzip.decompress(read("cat /proc/config.gz"))
    modules = read("cut -d' ' -f1-5 /proc/modules")
    names = {line.split()[0] for line in modules.splitlines()}
    notes = read("""while read -r name rest; do
    echo "$name $(od -An -tx1 -v /sys/module/$name/notes/.note.gnu.build-id | tr -d ' \\n')"
done </proc/modules""")
    ids = {}
    for line in notes.splitlines():
        name, raw = line.split()
        note = bytes.fromhex(raw.decode())
        hdr = struct.unpack("<III", note[:12])
        if hdr != (4, len(note)-16, 3) or note[12:16] != b"GNU\0" or len(note) <= 16:
            raise ValueError(("invalid GNU Build ID", name))
        ids[name] = note[16:].hex()
    if not ids or names != ids.keys() or identity() != initial:
        raise SystemExit("Inconsistent boot or module snapshot")
    a.out.mkdir()
    (a.out/"running.config").write_bytes(conf)
    (a.out/"proc-modules.txt").write_bytes(modules)
    with (a.out/"live-buildids.tsv").open("x", newline="") as fp:
        for name in sorted(ids):
            print(name.decode(), ids[name], sep="\t", file=fp)
    print("running.config", hashlib.sha256(conf).hexdigest(), "live modules", len(ids))


if __name__ == "__main__":
    main()
