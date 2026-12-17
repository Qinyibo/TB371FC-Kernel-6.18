#!/usr/bin/env python3
"""Compare the running OEM memory evidence to an unpacked TB371FC DTB."""

import argparse
import hashlib
import importlib.util
from pathlib import Path
import struct
import subprocess


def load_memory_helper(path):
    spec = importlib.util.spec_from_file_location("tb371fc_memory", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fdt(path, option, node, prop=None):
    args = ["fdtget", option, path, node]
    if prop is not None:
        args.append(prop)
    return subprocess.check_output(args, text=True).split()


def banks(path, node, helper):
    return list(helper.decode_ranges(fdt(path, "-tx", node, "reg")))


def overlaps(left, right):
    start, end = left
    hits = [(max(start, lo), min(end, hi)) for lo, hi in right]
    return [(lo, hi) for lo, hi in hits if lo < hi]


def describe(intervals):
    return ",".join(f"{start:#x}..{end:#x}" for start, end in intervals) or "none"


def covered(interval, regions):
    start, end = interval
    for lo, hi in sorted(regions):
        if lo <= start < hi:
            start = hi
            if start >= end:
                return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("helper", "runtime", "iomem", "candidate"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--mailbox-base", type=lambda value: int(value, 0),
                        help="Allocated mailbox base from the OEM boot log")
    args = parser.parse_args()
    helper = load_memory_helper(args.helper)
    candidate_banks = banks(args.candidate, "/memory@80000000", helper)
    reservations = helper.fdt_reserved_ranges(args.candidate, "fdtget")
    for path in (args.runtime, args.iomem, args.candidate):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
    print(f"Candidate memory: {len(candidate_banks)} banks, {sum(end-start for start,end in candidate_banks)} bytes")

    unexpected = []
    fixed_count = 0
    no_map_count = 0
    for name in fdt(args.runtime, "-l", "/reserved-memory"):
        node = f"/reserved-memory/{name}"
        props = fdt(args.runtime, "-p", node)
        if "status" in props and fdt(args.runtime, "-ts", node, "status") not in (["ok"], ["okay"]):
            continue
        if "reg" not in props:
            print(f"Dynamic OEM node {name}: {'no-map' if 'no-map' in props else 'mapped'}")
            continue
        for interval in helper.decode_ranges(fdt(args.runtime, "-tx", node, "reg")):
            fixed_count += 1
            no_map_count += "no-map" in props
            hits = overlaps(interval, candidate_banks)
            gaps = [hit for hit in hits if not covered(hit, reservations)]
            print(f"OEM {name} {'no-map' if 'no-map' in props else 'mapped'} {describe([interval])} candidate RAM={describe(hits)} uncovered={describe(gaps)}")
            unexpected.extend(gaps)

    blob = args.runtime.read_bytes()
    _, size, _, _, offset = struct.unpack_from(">5I", blob)
    reserve_count = 0
    for position in range(offset, size - 15, 16):
        start, length = struct.unpack_from(">QQ", blob, position)
        if not start and not length:
            break
        reserve_count += 1
        hits = overlaps((start, start + length), candidate_banks)
        gaps = [hit for hit in hits if not covered(hit, reservations)]
        print(f"OEM FDT reserve-map {describe([(start, start + length)])} uncovered={describe(gaps)}")
        unexpected.extend(gaps)

    runtime_banks = []
    for start, end in sorted(banks(args.runtime, "/memory", helper)):
        if runtime_banks and start == runtime_banks[-1][1]:
            runtime_banks[-1] = runtime_banks[-1][0], end
        else:
            runtime_banks.append((start, end))
    allowed = helper.usable_ranges(args.iomem.read_text(), runtime_banks)
    outside = [interval for interval in candidate_banks if not covered(interval, allowed)]
    if args.mailbox_base is not None:
        hi, lo = (int(cell, 16) for cell in fdt(args.runtime, "-tx", "/reserved-memory/mailbox_region", "size"))
        mailbox = args.mailbox_base, args.mailbox_base + (hi << 32 | lo)
        hits = overlaps(mailbox, candidate_banks)
        print(f"Measured OEM dynamic mailbox {describe([mailbox])} candidate RAM={describe(hits)}")
        unexpected.extend(hits)
    print(f"Active OEM fixed intervals: {fixed_count}, no-map: {no_map_count}, header reserve-map entries: {reserve_count}")
    print(f"Candidate banks outside OEM iomem usable union: {describe(outside)}")
    print(f"Unprotected OEM reservation overlaps: {describe(unexpected)}")
    return bool(unexpected or outside)


if __name__ == "__main__":
    raise SystemExit(main())
