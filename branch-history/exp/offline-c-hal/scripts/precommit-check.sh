#!/bin/bash
# Pre-commit sanity: encodings, line endings, stats block, doc/table agreement.
set -euo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
for f in HAL-INVENTORY.md MIN-BOOT-VENDOR.md; do
  python3 - "$f" <<'PY'
import sys
p = sys.argv[1]
b = open(p, "rb").read()
assert not b.startswith(b"\xef\xbb\xbf"), p + ": BOM"
assert b"\r\n" not in b, p + ": CRLF"
t = b.decode("utf-8")
print("%-20s utf-8 OK  %4d lines  %6d bytes  lf-only" % (p, len(t.splitlines()), len(b)))
PY
done

echo
echo "== stats block in the document =="
python3 - <<'PY'
import re
t = open("HAL-INVENTORY.md", encoding="utf-8").read()
m = re.search(r"<!-- stats:begin -->(.*?)<!-- stats:end -->", t, re.S)
lines = [l for l in m.group(1).splitlines() if l.strip()]
for l in lines:
    print("  " + l)
print("  -> %d keys" % len(lines))
PY

echo
echo "== service table rows =="
echo "  table data rows: $(( $(wc -l < evidence/hal-inventory-2026-11-30/service-table.md) - 2 ))"

echo
echo "== candidate manifest =="
cat candidates/tb371fc-min-boot-min-a/replaced-files.tsv | cut -f1,2 | sed 's/^/  /'
