#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Guard TB371FC kernel inputs. Review rows are questions, not requirements."""
import argparse
import csv
from collections import Counter
from pathlib import Path
from audit import config


def rules():
    seen = set()
    for row in Path(__file__).with_name("board.rules").read_text().splitlines():
        if not row or row.startswith("#"):
            continue
        level, area, *entries = row.split()
        if level not in {"keep", "m3", "review", "@keep", "@review"} or not entries:
            raise ValueError(row)
        for entry in entries:
            key, sep, val = entry.partition("=")
            if key in seen:
                raise ValueError(("duplicate rule", key))
            seen.add(key)
            if level.startswith("@"):
                if sep:
                    raise ValueError(entry)
                yield level[1:], area, key, "packaged"
            else:
                yield level, area, "CONFIG_"+key, val if sep else "y"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", type=Path, help="expanded .config after olddefconfig")
    ap.add_argument("modules", type=Path, help="modules.py modules.tsv")
    ap.add_argument("out", type=Path)
    ap.add_argument("--require-m3", action="store_true")
    ap.add_argument("--abi", choices=("board", "trial"), required=True)
    args = ap.parse_args()
    conf = {"CONFIG_"+key: val for key, val in config(args.config).items()}
    modules = {}
    failures = 0
    with args.modules.open() as fp:
        for row in csv.DictReader(fp, delimiter="\t"):
            modules.setdefault(row["name"], []).append(row["origin"])
            if row["unversioned"]:
                print("UNVERSIONED", row["filename"], row["unversioned"])
                failures += 1
            if row[args.abi+"_errors"]:
                print("ABI", row["filename"], row[args.abi+"_errors"])
                failures += 1
            if len(modules[row["name"]]) > 1:
                print("DUPLICATE", row["name"], modules[row["name"]])
                failures += 1
    if not modules:
        raise ValueError("empty module manifest")
    counts = Counter()
    with args.out.open("x", newline="") as fp:
        out = csv.writer(fp, delimiter="\t", lineterminator="\n")
        out.writerow(["level", "area", "key", "expected", "actual", "result"])
        for level, area, key, value in rules():
            if value == "packaged":
                actual = "+".join(modules.get(key, []))
                match = bool(actual)
            else:
                actual = conf.get(key, "omitted")
                match = actual == value
            if match:
                result = "match"
            elif level == "review" or (level == "m3" and not args.require_m3):
                result = "review"
            else:
                result = "fail"
                failures += 1
                print(key, value, actual)
            counts[level, result] += 1
            out.writerow([level, area, key, value, actual, result])
    print(dict(counts), "blocking mismatches:", failures)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
