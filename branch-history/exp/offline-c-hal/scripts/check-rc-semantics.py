#!/usr/bin/env python3
"""Prove that a candidate overlay only removed what it was supposed to remove.

Compares an original init .rc with its overlay and checks:

  * each target service is no longer defined
  * every other service block is present with byte-identical text
  * every `on` block is present, in the same order, byte-identical
  * every `import` line is present, in the same order
  * outside the removed service blocks, every original line survives verbatim,
    in order (this is the strict accounting: overlay minus marker lines must
    equal original minus removed blocks, line for line)
  * no service block appears in the overlay that was not in the original
  * optional required-action specs still hold (--require-file), which is how
    "qvrd_vndr.rc must keep the /data/vendor/qvr mkdir and the vblankoffdelay
    chown" is proven rather than asserted

The spec file format is TSV: <rc path or basename><TAB><trigger><TAB><substring>
Blank lines and lines starting with # are ignored.

Usage:
  check-rc-semantics.py --original O --overlay V --removed SVC [--removed SVC...]
                        [--marker-prefix TEXT] [--require-file spec.tsv]
Exit 0 = PASS, 1 = FAIL.
"""
import argparse
import os
import sys

KEYWORDS = ("on", "service", "import")


def token(line):
    return line.split(None, 1)[0] if line.split() else ""


def is_top_level(line):
    return bool(line) and not line[0].isspace()


def parse_blocks(lines):
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not is_top_level(line) or token(line) not in KEYWORDS:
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
        blocks.append({"kind": kind, "name": name, "start": start, "end": j})
        i = j
    return blocks


def load(path):
    raw = open(path, "rb").read()
    if b"\r\n" in raw:
        raise SystemExit("FAIL: CRLF in %s" % path)
    text = raw.decode("utf-8")
    lines = text.split("\n")
    if text.endswith("\n"):
        lines.pop()
    return lines


def block_text(lines, b):
    return "\n".join(lines[b["start"]:b["end"]])


def strip_markers(text, marker_prefix):
    """Drop our own marker lines before comparing block text.

    A removed service block sits between two keyword blocks, so the marker that
    replaces it lands inside the *preceding* `on` block's extent (init skips
    comments, so the block really does continue). The marker is our annotation,
    not original content, so it is filtered out of comparisons.
    """
    return "\n".join(l for l in text.split("\n") if not l.startswith(marker_prefix))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--original", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--removed", action="append", default=[])
    ap.add_argument("--marker-prefix", default="# [tb371fc-min-boot]")
    ap.add_argument("--require-file", default="")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    o = load(args.original)
    v = load(args.overlay)
    ob = parse_blocks(o)
    vb = parse_blocks(v)

    removed = set(args.removed)
    fails = []

    def check(ok, msg):
        if ok:
            if not args.quiet:
                print("  PASS  %s" % msg)
        else:
            print("  FAIL  %s" % msg)
            fails.append(msg)

    # 1. targets gone
    v_services = {b["name"] for b in vb if b["kind"] == "service"}
    for svc in sorted(removed):
        check(svc not in v_services, "service %s is no longer defined" % svc)

    # 2/3. surviving services byte-identical, no invented services
    o_services = {}
    for b in ob:
        if b["kind"] == "service":
            o_services.setdefault(b["name"], []).append(b)
    v_services_map = {}
    for b in vb:
        if b["kind"] == "service":
            v_services_map.setdefault(b["name"], []).append(b)

    for name in sorted(set(o_services) - removed):
        if name not in v_services_map:
            check(False, "service %s was dropped but is not a target" % name)
            continue
        otext = [block_text(o, b) for b in o_services[name]]
        vtext = [block_text(v, b) for b in v_services_map[name]]
        check(otext == vtext, "service %s kept byte-identically" % name)

    extra = set(v_services_map) - set(o_services)
    check(not extra, "no service appeared that was not in the original%s"
          % ("" if not extra else ": " + ", ".join(sorted(extra))))

    # 4. on blocks preserved in order (markers filtered out, they are ours)
    o_on = [block_text(o, b) for b in ob if b["kind"] == "on"]
    v_on = [strip_markers(block_text(v, b), args.marker_prefix)
            for b in vb if b["kind"] == "on"]
    check(o_on == v_on, "all %d on-block(s) preserved byte-identically, same order" % len(o_on))

    # 5. imports preserved in order
    o_imp = [o[b["start"]] for b in ob if b["kind"] == "import"]
    v_imp = [v[b["start"]] for b in vb if b["kind"] == "import"]
    check(o_imp == v_imp, "all %d import line(s) preserved" % len(o_imp))

    # 6. strict line accounting outside the removed blocks
    removed_ranges = [(b["start"], b["end"]) for b in ob
                      if b["kind"] == "service" and b["name"] in removed]
    drop = set()
    for s, e in removed_ranges:
        drop.update(range(s, e))
    kept_original = [o[i] for i in range(len(o)) if i not in drop]
    overlay_body = [l for l in v if not l.startswith(args.marker_prefix)]
    removed_lines = sum(e - s for s, e in removed_ranges)
    markers = len(v) - len(overlay_body)

    check(kept_original == overlay_body,
          "outside the removed blocks every line survives verbatim "
          "(%d lines, %d removed)" % (len(kept_original), removed_lines))
    check(markers == len(removed_ranges),
          "one marker line per removed block (%d markers / %d blocks)"
          % (markers, len(removed_ranges)))
    check(len(o) - removed_lines + markers == len(v),
          "line count balances: %d - %d + %d = %d" % (len(o), removed_lines, markers, len(v)))

    # 7. required actions from the spec file
    if args.require_file and os.path.exists(args.require_file):
        base = os.path.basename(args.original)
        specs = []
        for line in open(args.require_file, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                raise SystemExit("bad spec line: %r" % line)
            rc, trigger, needle = parts[0], parts[1], parts[2]
            if os.path.basename(rc) == base:
                specs.append((trigger, needle))
        for trigger, needle in specs:
            found = False
            for b in vb:
                if b["kind"] != "on":
                    continue
                header = v[b["start"]].strip()
                if header != "on " + trigger:
                    continue
                body = "\n".join(v[b["start"]:b["end"]])
                if needle in body:
                    found = True
                    break
            check(found, "required action kept: on %s -> %s" % (trigger, needle))

    print("  %s  %s" % ("RESULT: PASS" if not fails else "RESULT: FAIL",
                        "%s (%d checks failed)" % (os.path.basename(args.overlay), len(fails))))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
