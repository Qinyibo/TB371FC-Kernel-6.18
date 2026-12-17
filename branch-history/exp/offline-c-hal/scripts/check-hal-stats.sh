#!/bin/bash
# Verify that the numbers written in HAL-INVENTORY.md still match the vendor tree.
#
#  1. recompute the authoritative stats from the tree
#  2. compare them key by key with the `<!-- stats:begin -->` block in the doc
#  3. cross-check the derived tables: service-index rows, service-tiers rows and
#     the tier sum must all equal service.unique
#
# Exit 0 = PASS, 1 = FAIL. Nothing is written.
set -uo pipefail
cd "$(dirname "$0")/.."
TREE="${TREE:-/var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree}"
EV=evidence/hal-inventory-2026-11-30
DOC=HAL-INVENTORY.md
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fail=0
note() { printf '  %s\n' "$*"; }

echo "== check-hal-stats =="
if [ ! -d "$TREE/etc/init" ]; then
  echo "FAIL: vendor tree not reachable: $TREE" >&2
  exit 1
fi

bash scripts/hal-stats.sh "$TREE" "$EV/tier-counts.txt" > "$tmp/now.kv"
python3 - "$DOC" > "$tmp/doc.kv" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"<!-- stats:begin -->(.*?)<!-- stats:end -->", text, re.S)
if not m:
    print("ERROR missing stats block", file=sys.stderr)
    raise SystemExit(1)
for line in m.group(1).splitlines():
    line = line.strip()
    if line:
        print(line)
PY
if [ $? -ne 0 ]; then
  echo "FAIL: no machine-checkable stats block in $DOC" >&2
  exit 1
fi

echo
echo "-- tree vs document --"
if diff -u "$tmp/now.kv" "$tmp/doc.kv" > "$tmp/stats.diff"; then
  note "PASS: $(wc -l < "$tmp/now.kv") keys identical"
else
  note "FAIL: stats block drifted from the tree"
  sed 's/^/    /' "$tmp/stats.diff"
  fail=1
fi

echo
echo "-- derived table arithmetic --"
uniq=$(awk -F= '$1=="service.unique"{print $2}' "$tmp/now.kv")
idx_rows=$(( $(wc -l < "$EV/service-index.tsv") - 1 ))
tier_rows=$(( $(wc -l < "$EV/service-tiers.tsv") - 1 ))
tier_sum=$(awk -F= '$1 ~ /^tier\.T/ {s+=$2} END{print s+0}' "$tmp/now.kv")
tbl_rows=$(( $(wc -l < "$EV/service-table.md") - 2 ))

for pair in "service-index.tsv:$idx_rows" "service-tiers.tsv:$tier_rows" \
            "service-table.md:$tbl_rows" "tier-sum:$tier_sum"; do
  name="${pair%%:*}"; got="${pair##*:}"
  if [ "$got" = "$uniq" ]; then
    note "PASS: $name rows = $got = service.unique"
  else
    note "FAIL: $name rows = $got, expected $uniq"
    fail=1
  fi
done

echo
if [ "$fail" -eq 0 ]; then
  echo "RESULT: PASS (authoritative service count: $uniq)"
else
  echo "RESULT: FAIL"
fi
exit "$fail"
