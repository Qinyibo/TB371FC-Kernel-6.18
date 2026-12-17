#!/usr/bin/env python3
"""Replace the `<!-- stats:begin --> ... <!-- stats:end -->` block in a markdown
file with key=value lines read from stdin.

Used by scripts/regen-hal-inventory.sh so the numbers in HAL-INVENTORY.md are
always the ones the tree currently produces. scripts/check-hal-stats.sh then
recomputes independently and fails if the block was hand-edited.

Usage: update-hal-stats-block.py <markdown-file>  < stats.kv
"""
import sys

BEGIN = "<!-- stats:begin -->"
END = "<!-- stats:end -->"


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    lines = [l.rstrip("\n") for l in sys.stdin if l.strip()]
    for l in lines:
        if "=" not in l:
            raise SystemExit("bad stats line: %r" % l)

    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    i = text.find(BEGIN)
    j = text.find(END)
    if i < 0 or j < 0 or j < i:
        raise SystemExit("stats markers not found in %s" % path)

    block = "\n".join([BEGIN] + lines + [END])
    head = text[:i]
    tail = text[j + len(END):]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(head + block + tail)
    print("stats block updated: %d keys" % len(lines))


if __name__ == "__main__":
    main()
