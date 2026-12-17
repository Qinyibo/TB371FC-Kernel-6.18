#!/usr/bin/env python3
"""Remove only the named `service` blocks from an Android init .rc file.

Why this exists: replacing a whole rc file with a stub also deletes whatever
else the file carries. `qvrd_vndr.rc` creates /data/vendor/qvr in
`on post-fs-data` and fixes vblankoffdelay ownership in `on boot`; `sxrd.rc`
creates /data/vendor/sxr. Stubbing those files silently dropped real init
actions.

This tool does a structural, line-exact edit instead:

  * a block starts at a line whose first non-space token is on|service|import
    at column 0; continuation lines (indented, or joined by a trailing
    backslash) belong to it
  * blank lines and column-0 comments after a block belong to it, because init
    skips them and the next block starts at the next keyword
  * only blocks whose header is `service <name>` with <name> in --remove are
    touched; each becomes exactly one marker comment line
  * every other byte is preserved verbatim

The result is checked by scripts/check-rc-semantics.py, which re-parses both
files and asserts every non-target action survived.

Usage:
  remove-rc-service.py --in <rc> --out <rc> --remove <svc> [--remove <svc>...]
                       [--marker-prefix TEXT]

Prints one JSON object on stdout describing what was removed.
Exit 0 = ok, 2 = usage/tree problem, 1 = the file is not safe to transform.
"""
import argparse
import json
import sys

KEYWORDS = ("on", "service", "import")


def split_lines(text):
    lines = text.split("\n")
    trailing_newline = text.endswith("\n")
    if trailing_newline:
        lines.pop()
    return lines, trailing_newline


def token(line):
    return line.split(None, 1)[0] if line.split() else ""


def is_top_level(line):
    return bool(line) and not line[0].isspace()


def parse_blocks(lines):
    """Return (blocks, standalone).

    blocks: list of dicts {kind, name, start, end} with end exclusive.
    standalone: list of line indices that belong to no block (leading blanks
    and comments before the first keyword).
    """
    blocks = []
    standalone = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not is_top_level(line) or token(line) not in KEYWORDS:
            standalone.append(i)
            i += 1
            continue
        kind = token(line)
        name = ""
        if kind == "service":
            parts = line.split()
            name = parts[1] if len(parts) > 1 else ""
        start = i
        j = i
        while j < n:
            cur = lines[j]
            if j > start and is_top_level(cur) and token(cur) in KEYWORDS:
                break
            j += 1
        # a trailing backslash continuation cannot cross a keyword line; the
        # parser above already handles indentation, this only guards odd input
        blocks.append({"kind": kind, "name": name, "start": start, "end": j})
        i = j
    return blocks, standalone


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", dest="dst", required=True)
    ap.add_argument("--remove", action="append", default=[])
    ap.add_argument("--marker-prefix", default="# [tb371fc-min-boot]")
    args = ap.parse_args()

    if not args.remove:
        raise SystemExit("--remove is required at least once")

    raw = open(args.src, "rb").read()
    if b"\r\n" in raw:
        print("refuse: CRLF line endings in %s" % args.src, file=sys.stderr)
        return 1
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        print("refuse: %s is not UTF-8: %s" % (args.src, e), file=sys.stderr)
        return 1

    lines, trailing_newline = split_lines(text)
    blocks, standalone = parse_blocks(lines)

    targets = set(args.remove)
    declared = {b["name"] for b in blocks if b["kind"] == "service"}
    missing = targets - declared
    if missing:
        print("refuse: %s does not declare %s" % (args.src, sorted(missing)),
              file=sys.stderr)
        return 1

    drop = []           # (start, end, name)
    out_lines = []
    removed_info = []
    i = 0
    n = len(lines)
    by_start = {b["start"]: b for b in blocks}
    while i < n:
        b = by_start.get(i)
        if b is None:
            out_lines.append(lines[i])
            i += 1
            continue
        if b["kind"] == "service" and b["name"] in targets:
            removed_info.append({
                "service": b["name"],
                "start_line": b["start"] + 1,
                "end_line": b["end"],
                "lines": b["end"] - b["start"],
            })
            out_lines.append("%s removed service %s (%d lines, original lines %d-%d)"
                             % (args.marker_prefix, b["name"], b["end"] - b["start"],
                                b["start"] + 1, b["end"]))
            i = b["end"]
            continue
        out_lines.extend(lines[b["start"]:b["end"]])
        i = b["end"]

    if not removed_info:
        print("refuse: nothing removed from %s" % args.src, file=sys.stderr)
        return 1

    body = "\n".join(out_lines)
    if trailing_newline:
        body += "\n"
    with open(args.dst, "wb") as fh:
        fh.write(body.encode("utf-8"))

    kept_services = [b["name"] for b in blocks
                     if b["kind"] == "service" and b["name"] not in targets]
    kept_triggers = [lines[b["start"]].strip() for b in blocks if b["kind"] == "on"]
    print(json.dumps({
        "source": args.src,
        "output": args.dst,
        "removed": removed_info,
        "kept_services": kept_services,
        "kept_triggers": kept_triggers,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
