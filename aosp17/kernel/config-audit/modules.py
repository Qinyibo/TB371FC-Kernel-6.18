#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Report exactly which shipped ARM64 modules a kernel change would invalidate."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess


def read(*args):
    return subprocess.check_output(args, text=True).strip()


def imports_or_exports(option, path):
    rows = read("modprobe", option, path).splitlines()
    return {sym: int(crc, 16) for crc, sym in (line.split() for line in rows)}


def kernel(obj):
    builtins = {}
    for row in (obj / "Module.symvers").read_text().splitlines():
        crc, sym, provider, *_ = row.split()
        if provider == "vmlinux":
            builtins[sym] = int(crc, 16)
    release = (obj / "include/config/kernel.release").read_text().strip()
    return builtins, release + " SMP preempt mod_unload modversions aarch64"


def main():
    ap = ArgumentParser(description=__doc__)
    for name in ("board", "trial", "boot_modules", "vendor_modules", "live_buildids", "output"):
        ap.add_argument(name, type=Path)
    a = ap.parse_args()
    modules = {}
    live = dict(row.split() for row in a.live_buildids.read_text().splitlines())
    matched = set()
    if not live:
        raise ValueError("empty /sys/module Build ID list")
    for loc, tree in (("boot", a.boot_modules), ("vendor", a.vendor_modules)):
        paths = sorted(tree.rglob("*.ko"))
        if not paths:
            raise ValueError(tree)
        for path in paths:
            name = read("modinfo", "-F", "name", path)
            if not name or (loc, name) in modules:
                raise ValueError(("duplicate or empty module", name))
            modules[loc, name] = path
    names = {name for loc, name in modules}
    worlds = [kernel(obj) for obj in (a.board, a.trial)]
    exports_by_module = {}
    providers = {}
    for (_, name), path in modules.items():
        exports = {}
        if "__ksymtab" in read("llvm-readelf", "-SW", path):
            exports = imports_or_exports("--show-exports", path)
        # Duplicate providers can be selected in either load order. Checking
        # just the intersection would accept a missing export on one side.
        if name in exports_by_module and exports_by_module[name] != exports:
            before = exports_by_module[name]
            diff = sorted(k for k in before.keys() | exports.keys() if before.get(k) != exports.get(k))
            raise ValueError(("conflicting exports", path, diff))
        exports_by_module[name] = exports
        for sym, crc in exports.items():
            if providers.setdefault(sym, name) != name:
                raise ValueError(("duplicate providers", sym, providers[sym], name))
            for table, _ in worlds:
                if table.setdefault(sym, crc) != crc:
                    raise ValueError(("conflicting exports", path, sym))
    a.output.mkdir()
    stats = Counter(loc for loc, _ in modules)
    stats.update(loaded_names=len(live), packaged=len(modules), unique_names=len(names), live_only=len(live.keys()-names))
    print("not packaged:", sorted(live.keys()-names))
    with (a.output/"modules.tsv").open("w", newline="") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(["name", "origin", "filename", "sha256", "build_id", "live_id", "live_match", "depends",
                      "imports", "module_layout", "unversioned", "board_errors", "trial_errors"])
        for (origin, name), path in sorted(modules.items()):
            build = re.search(r"Build ID: ([0-9a-f]+)", read("llvm-readelf", "-n", path))[1]
            if live.get(name) == build:
                matched.add(name)
            magic = read("modinfo", "-F", "vermagic", path)
            deps = read("modinfo", "-F", "depends", path)
            imports = imports_or_exports("--show-modversions", path)
            layout = imports["module_layout"]
            # A modpost warning can drop the row from __versions altogether.
            rows = read("llvm-nm", "--undefined-only", "--extern-only", "-P", path)
            required = {fields[0] for line in rows.splitlines()
                        if (fields := line.split())[1] == "U"}
            missing = sorted(required - imports.keys())
            if missing:
                print("unversioned:", origin, path.name, *missing)
            stats["unversioned_imports"] += len(missing)
            stats["imports"] += len(imports)
            errors = []
            for target, (table, want) in zip(("board", "trial"), worlds):
                bad = [s for s, crc in imports.items() if not crc or table.get(s) != crc]
                if magic != want:
                    bad.append("vermagic")
                stats[target+"_bad_modules"] += bool(bad)
                stats[target+"_mismatches"] += len(bad)
                errors.append(",".join(sorted(bad)))
            out.writerow([name, origin, path.name, hashlib.sha256(path.read_bytes()).hexdigest(),
                          build, live.get(name, ""), int(live.get(name) == build), deps, len(imports), hex(layout), ",".join(missing), *errors])
    print("unmatched live IDs:", sorted(live.keys()-matched))
    stats["matched_live_names"] = len(matched)
    built = set()
    with (a.output/"modules-order.tsv").open("w", newline="") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(["object", "name", "packaged_by_name", "loaded_by_name"])
        for line in (a.board/"modules.order").read_text().splitlines():
            name = Path(line).stem.replace("-", "_")
            built.add(name)
            out.writerow([line, name, int(name in names), int(name in live)])
    stats.update(built_names=len(built), not_packaged_by_name=len(built-names),
                 additional_packaged_names=len(names-built))
    print("outside modules.order:", sorted(names-built))
    for target, (table, _) in zip(("board", "trial"), worlds):
        stats[target+"_layout"] = hex(table["module_layout"])
    summary = json.dumps(stats, sort_keys=True, indent=2)
    (a.output/"modules.json").write_text(summary+"\n")
    print(summary)
    if stats["board_bad_modules"] or stats["live_only"]:
        raise SystemExit("Baseline incomplete, do not trust the comparison")


if __name__ == "__main__":
    main()
