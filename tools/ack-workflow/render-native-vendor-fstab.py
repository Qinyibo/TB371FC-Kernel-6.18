#!/usr/bin/env python3
"""Replace the measured ColorOS storage entries in an offline vendor tree."""

import argparse
import os
import re
import tempfile
from pathlib import Path


OLD_LOGICAL = {b"/system", b"/system_ext", b"/product", b"/vendor", b"/odm"}
NATIVE_ROWS = {
    b"/misc": b"/dev/block/by-name/misc /misc emmc defaults defaults",
    b"/metadata": (
        b"/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev "
        b"wait,first_stage_mount"
    ),
    b"/data": (
        b"/dev/block/by-name/userdata /data f2fs noatime,nosuid,nodev,discard "
        b"latemount,wait,fileencryption=aes-256-xts:aes-256-cts:v2,"
        b"metadata_encryption=aes-256-xts,keydirectory=/metadata/vold/tb371fc/metadata_encryption"
    ),
}


def render(original):
    targets = OLD_LOGICAL | NATIVE_ROWS.keys()
    seen = set()
    result = []
    for number, line in enumerate(original.splitlines(keepends=True), 1):
        fields = line.split()
        if not fields or fields[0].startswith(b"#"):
            result.append(line)
            continue
        if len(fields) != 5:
            raise ValueError(f"line {number}: expected five fstab columns")
        source, mount, filesystem, options, flags = fields
        if mount not in targets:
            result.append(line)
            continue
        if mount in seen:
            raise ValueError(f"line {number}: duplicate {os.fsdecode(mount)}")
        if mount in OLD_LOGICAL:
            valid = (
                source == mount[1:]
                and filesystem == b"ext4"
                and {b"logical", b"first_stage_mount"} <= set(flags.split(b","))
            )
        elif mount == b"/metadata":
            valid = source == b"/dev/block/by-name/metadata" and filesystem == b"ext4"
        elif mount == b"/misc":
            valid = (
                source in (b"/dev/block/bootdevice/by-name/misc", b"/dev/block/by-name/misc")
                and (filesystem, options, flags) == (b"emmc", b"defaults", b"defaults")
            )
        else:
            valid = (
                source in (b"/dev/block/bootdevice/by-name/userdata", b"/dev/block/by-name/userdata")
                and filesystem == b"f2fs"
                and b"wrappedkey_v0" in re.split(rb"[,+:=]", options + b"," + flags)
            )
        if not valid:
            raise ValueError(f"line {number}: unexpected stock row for {os.fsdecode(mount)}")
        seen.add(mount)
        if mount in NATIVE_ROWS:
            ending = line[len(line.rstrip(b"\r\n")):]
            result.append(NATIVE_ROWS[mount] + ending)
    if missing := targets - seen:
        raise ValueError("missing stock rows: " + ", ".join(map(os.fsdecode, sorted(missing))))
    return b"".join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        payload = render(args.source.read_bytes())
        with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as temporary:
            staging = Path(temporary.name)
        try:
            staging.write_bytes(payload)
            os.link(staging, args.output)
        finally:
            staging.unlink()
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
