#!/usr/bin/env python3
"""Validate or apply the ordered TB371FC patch series without silent skips."""

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tb371fc"
SERIES = json.loads((BOARD / "series.json").read_text())


def run(tree, *args, check=True):
    return subprocess.run(["git", "-C", str(tree), *args], text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=check)


def patch_paths(patch):
    result = subprocess.run(["git", "apply", "--numstat", str(patch)], cwd=ROOT,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            check=False)
    if result.returncode:
        raise SystemExit(f"cannot parse {patch}: {result.stderr.strip()}")
    paths = set()
    for line in result.stdout.splitlines():
        fields = line.split("\t", 2)
        if len(fields) == 3:
            paths.add(fields[2])
    return paths


def validate_metadata():
    entries = SERIES["patches"]
    ids = [entry["id"] for entry in entries]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate patch id")
    seen = set()
    owned = {}
    for entry in entries:
        ident = entry["id"]
        missing = set(entry["depends_on"]) - seen
        if missing:
            raise SystemExit(f"{ident}: dependency not applied before entry: {sorted(missing)}")
        conflicts = set(entry["conflicts"]) & seen
        if conflicts:
            raise SystemExit(f"{ident}: conflicts with already selected patches: {sorted(conflicts)}")
        patch = BOARD / "patches" / entry["file"]
        if not patch.is_file():
            raise SystemExit(f"{ident}: missing patch file {patch}")
        paths = patch_paths(patch)
        declared = set(entry["paths"])
        if paths != declared:
            raise SystemExit(f"{ident}: declared paths differ from patch: declared={sorted(declared)} actual={sorted(paths)}")
        duplicates = sorted(path for path in paths if path in owned)
        if duplicates:
            raise SystemExit(f"{ident}: duplicate path ownership: {duplicates}")
        if entry["default"]:
            seen.add(ident)
            owned.update({path: ident for path in paths})
    print(f"validated {len(entries)} patch entries and {len(owned)} unique source paths")


def apply(tree):
    tree = Path(tree).resolve()
    if not (tree / ".git").exists():
        raise SystemExit(f"not a git source tree: {tree}")
    applied = set()
    for entry in SERIES["patches"]:
        if not entry["default"]:
            continue
        ident = entry["id"]
        if set(entry["depends_on"]) - applied:
            raise SystemExit(f"{ident}: missing dependency")
        patch = BOARD / "patches" / entry["file"]
        check = run(tree, "apply", "--check", "--index", str(patch), check=False)
        if check.returncode:
            raise SystemExit(f"{ident}: apply check failed:\n{check.stderr}")
        run(tree, "apply", "--index", "--whitespace=nowarn", str(patch))
        applied.add(ident)
    print(f"applied {len(applied)} default patches")


parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="command", required=True)
sub.add_parser("check")
apply_parser = sub.add_parser("apply")
apply_parser.add_argument("source")
args = parser.parse_args()
validate_metadata()
if args.command == "apply":
    apply(args.source)
