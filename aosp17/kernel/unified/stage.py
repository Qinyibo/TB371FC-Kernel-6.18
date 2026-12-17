#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Select only ordered Kbuild outputs. No historical module directory is an input."""
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def name(path):
    return path.stem.replace("-", "_")


def select(obj, oot, wanted):
    result = {}
    for root in (obj, oot):
        for line in (root / "modules.order").read_text().splitlines():
            path = (root / line).with_suffix(".ko").resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(("invalid Kbuild output", path))
            key = name(path)
            if root == oot and key not in wanted:
                raise ValueError(("unassigned board driver", path))
            if key in wanted:
                if key in result or wanted[key] != path.name:
                    raise ValueError(("ambiguous driver", path))
                result[key] = path
    if result.keys() != wanted.keys():
        raise ValueError(("missing modules", wanted.keys()-result.keys()))
    return result


def depmod(obj, boot):
    release = (obj / "include/config/kernel.release").read_text().strip()
    with tempfile.TemporaryDirectory(dir=boot.parent) as tmp:
        root = Path(tmp, "lib", "modules", release)
        root.mkdir(parents=True)
        for file in boot.glob("*.ko"):
            (root / file.name).hardlink_to(file)
        for item in ("modules.builtin", "modules.builtin.modinfo"):
            shutil.copyfile(obj / item, root / item)
        shutil.copyfile(HERE / "boot.load", root / "modules.order")
        run = subprocess.run(["depmod", "-b", tmp, "-e", "-F", obj / "System.map", release],
                             text=True, stderr=subprocess.PIPE, check=True)
        if run.stderr:
            raise ValueError(run.stderr)
        for item in ("modules.alias", "modules.softdep"):
            shutil.copyfile(root / item, boot / item)
        lines = (root / "modules.dep").read_text().splitlines()
        if {s.split(":")[0] for s in lines} != {p.name for p in boot.glob("*.ko")}:
            raise ValueError("incomplete depmod output")
        with (boot / "modules.dep").open("x") as dest:
            for line in lines:
                print(" ".join("/lib/modules/" + word for word in line.split()), file=dest)
    shutil.copyfile(HERE / "boot.load", boot / "modules.load")


def stage(build, dest):
    obj, oot = build / "out", build / "oot"
    layout = {"boot": (HERE / "boot.load").read_text().splitlines(),
              "vendor": (HERE / "vendor.list").read_text().splitlines()}
    files = layout["boot"] + layout["vendor"]
    wanted = {name(Path(f)): f for f in files}
    if len(wanted) != len(files):
        raise ValueError("two copies of a module")
    sources = select(obj, oot, wanted)
    dest.mkdir()
    with (dest / "sources.tsv").open("x") as stream:
        rows = csv.writer(stream, delimiter="\t", lineterminator="\n")
        rows.writerow(["file", "kbuild", "sha256_before_strip", "sha256"])
        for partition, names in layout.items():
            part = dest / partition
            part.mkdir()
            for item in names:
                src = sources[name(Path(item))]
                dst = part / item
                subprocess.run(["llvm-strip", "--strip-debug", "-o", dst, src], check=True)
                rows.writerow([dst.relative_to(dest), src.relative_to(build),
                               hashlib.sha256(src.read_bytes()).hexdigest(),
                               hashlib.sha256(dst.read_bytes()).hexdigest()])
    depmod(obj, dest / "boot")
    print("staged", len(files), "unique modules", len(layout["boot"]), "boot", len(layout["vendor"]), "vendor")


if __name__ == "__main__":
    build, dest = map(Path, sys.argv[1:])
    stage(build.resolve(strict=True), dest)
