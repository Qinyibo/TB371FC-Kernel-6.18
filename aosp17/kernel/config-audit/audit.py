#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Account for every arm64 symbol, including entries omitted from .config."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import re


def config(path):
    values = {}
    for line in path.read_text().splitlines():
        if m := re.fullmatch(r"CONFIG_(\w+)=(.*)", line):
            key, raw = m.groups()
            value = json.loads(raw) if raw.startswith('"') else raw
        elif m := re.fullmatch(r"# CONFIG_(\w+) is not set", line):
            key, value = m[1], "n"
        elif line and not line.startswith("#"):
            raise ValueError((path, line))
        else:
            continue
        if key in values:
            raise ValueError((path, key, "duplicate"))
        values[key] = value
    return values


def parsed(path, config_values):
    symbols = {}
    locations = defaultdict(list)
    for line in path.read_text().splitlines():
        key, kind, value, access, prompt, depends, where = line.split("\t")
        if key in symbols and symbols[key][:2] != (kind, value):
            raise ValueError((key, "inconsistent Kconfig definitions"))
        symbols[key] = kind, value, access, prompt, depends
        locations[key].append(where)
    for key, value in config_values.items():
        if key not in symbols or symbols[key][1] != value:
            raise ValueError((key, value, symbols.get(key), "check Kbuild environment"))
    return symbols, locations


def run():
    ap = ArgumentParser(description=__doc__)
    for arg in ("board", "gki", "candidate", "symbols", "gki_symbols",
                "candidate_symbols", "out"):
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    live, gki, proposed = map(config, (args.board, args.gki, args.candidate))
    board, locations = parsed(args.symbols, live)
    standard, _ = parsed(args.gki_symbols, gki)
    trial, _ = parsed(args.candidate_symbols, proposed)
    if board.keys() != standard.keys() or board.keys() != trial.keys():
        raise ValueError("all three symbol universes must match")
    stats = Counter()
    by_area = defaultdict(Counter)
    headers = ["symbol", "kind", "running", "in_running_config", "ack_gki", "candidate",
               "comparison", "proposal", "board_access", "subsystem", "prompt",
               "direct_dependencies_at_runtime_config", "defined_at"]
    args.out.mkdir()
    with (args.out/"symbols.tsv").open("w", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t", lineterminator="\n")
        writer.writerow(headers)
        for key in sorted(board):
            kind, value, access, prompt, depends = board[key]
            other, new = standard[key][1], trial[key][1]
            area = "/".join(locations[key][0].split("/")[:-1][:2])
            if value == other:
                verdict = "same"
            elif kind not in ("boolean", "bool", "tristate"):
                verdict = "parameter"
            elif value == "n":
                verdict = "gki_enabled"
            elif other == "n":
                verdict = "board_enabled"
            else:
                verdict = "linkage"
            change = "changed" if value != new else "same"
            writer.writerow(["CONFIG_"+key, kind, value, int(key in live), other, new,
                             verdict, change, access, area, prompt, depends,
                             ";".join(locations[key])])
            by_area[area][verdict] += 1
            stats[verdict] += 1
            stats["total"] += 1
            stats["candidate_changes"] += int(change == "changed")
    stats["explicit"] = len(live)
    stats["omitted"] = len(board)-len(live)
    stats["gki_serialized_diff"] = sum(live.get(k) != gki.get(k) for k in live.keys() | gki.keys())
    for k in ("y","m","n"):
        stats["explicit_"+k] = sum(v == k for v in live.values())
    stats["other"] = len(live)-sum(stats["explicit_"+k] for k in ("y","m","n"))
    with (args.out/"subsystems.tsv").open("w", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t", lineterminator="\n")
        cats = ["same", "gki_enabled", "board_enabled", "linkage", "parameter"]
        writer.writerow(["subsystem", "total", *cats])
        for area, counts in sorted(by_area.items()):
            writer.writerow([area, sum(counts.values()), *[counts[k] for k in cats]])
    summary = json.dumps(stats, sort_keys=True, indent=2)
    (args.out/"summary.json").write_text(summary+"\n")
    print(summary)


if __name__ == "__main__":
    run()
