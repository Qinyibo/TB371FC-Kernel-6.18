#!/usr/bin/env python3
"""Static sanity check for Android init .rc files.

This is NOT init's parser. There is no init binary in the vendor tree to call, so
this checker validates the properties a stub can get wrong and a hand edit can
break without any build step noticing:

  * the file is UTF-8, has no NUL, no CRLF, no BOM
  * `on`, `service`, `import` appear at column 0; nothing else does
  * every indented command line belongs to a preceding block
  * a `service` line has a name and a path, and the path looks like a path
  * service names are unique within the file
  * an `on` line carries a trigger
  * a trailing backslash continuations is followed by an indented line
  * --kind stub: comments and blank lines only

Limits are printed with the result so nobody mistakes it for a real parse.

Usage:
  check-init-rc.py [--kind vendor|stub] [--quiet] <file> [<file> ...]
Exit code 0 = PASS, 1 = FAIL.
"""
import argparse
import re
import sys

TOPLEVEL = {"on", "service", "import"}


def check(path, kind):
    issues = []       # (level, line_no, message)
    notes = []

    raw = open(path, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        issues.append(("error", 0, "UTF-8 BOM at start of file"))
        raw = raw[3:]
    if b"\r\n" in raw:
        issues.append(("error", 0, "CRLF line endings"))
    if b"\x00" in raw:
        issues.append(("error", 0, "NUL byte in file"))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return [("error", 0, "not UTF-8: %s" % e)], notes

    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    have_block = False
    services = {}
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()

        if kind == "stub":
            if stripped and not stripped.startswith("#"):
                issues.append(("error", i, "stub must contain comments only: %r" % stripped[:60]))
            continue

        if not stripped:
            continue
        if stripped.startswith("#"):
            continue

        indented = line[0] in " \t"
        first = stripped.split()[0]

        if indented:
            if not have_block:
                issues.append(("error", i, "indented command with no preceding on/service block"))
            if stripped.endswith("\\") and i == len(lines):
                issues.append(("error", i, "trailing line continuation at end of file"))
            continue

        have_block = False
        if first == "on":
            have_block = True
            if len(stripped.split()) < 2:
                issues.append(("error", i, "on with no trigger"))
        elif first == "service":
            have_block = True
            parts = stripped.split()
            if len(parts) < 3:
                issues.append(("error", i, "service needs <name> <path>: %r" % stripped[:60]))
            else:
                name, binary = parts[1], parts[2]
                if "/" not in binary:
                    issues.append(("warning", i, "service binary has no path separator: %r" % binary))
                if name in services:
                    issues.append(("error", i, "duplicate service name %r (first seen line %d)"
                                   % (name, services[name])))
                else:
                    services[name] = i
        elif first == "import":
            if len(stripped.split()) < 2:
                issues.append(("error", i, "import with no path"))
        else:
            issues.append(("error", i, "unindented line is not on/service/import: %r" % stripped[:60]))

    if kind == "vendor" and len(services) == 0:
        notes.append("no service definitions (on/import only)")

    notes.append("services: %d" % len(services))
    notes.append("lines: %d" % len(lines))
    return issues, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["vendor", "stub"], default="vendor")
    ap.add_argument("--quiet", action="store_true", help="only print failures")
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()

    bad = 0
    for path in args.files:
        issues, notes = check(path, args.kind)
        errors = [x for x in issues if x[0] == "error"]
        warns = [x for x in issues if x[0] == "warning"]
        status = "PASS" if not errors else "FAIL"
        if not args.quiet or errors:
            print("%s %s  (%s)" % (status, path, ", ".join(notes)))
        for level, line_no, msg in errors + warns:
            print("    %-7s line %-4d %s" % (level, line_no, msg))
        if errors:
            bad += 1

    print("checked %d file(s): %d FAIL" % (len(args.files), bad))
    print("note: static check only; init's own parser is not available offline "
          "(no /system/bin/init in the vendor tree)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
