#!/bin/bash
# Rebuild every derived artifact of the HAL inventory from the read-only tree,
# reassemble HAL-INVENTORY.md from its three parts, then refresh the
# machine-checkable stats block inside it.
#
#   head-sections.md  hand-written prose 0-4  (contains the stats markers)
#   service-table.md  generated 203-row table (section 5)
#   tail-sections.md  hand-written prose 6-9
#
# Verify afterwards with: bash scripts/check-hal-stats.sh
set -euo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
TREE=/var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree
EV=evidence/hal-inventory-2026-11-30

echo "== 1. extract =="
bash scripts/hal-inventory-extract.sh "$TREE" > "$EV/vendor-extract.tsv" 2> "$EV/extract.err"
bash scripts/hal-rc-audit.sh "$TREE"          > "$EV/rc-audit.txt"
bash scripts/hal-init-triggers.sh "$TREE"     > "$EV/init-triggers.txt"
bash scripts/hal-seccomp-audit.sh "$TREE"     > "$EV/seccomp-audit.txt"

echo "== 2. index + classify =="
bash scripts/hal-service-index.sh "$EV/vendor-extract.tsv" > "$EV/service-index.tsv"
python3 scripts/hal-classify.py "$EV/service-index.tsv" --tsv > "$EV/service-tiers.tsv" 2> "$EV/tier-counts.txt"
python3 scripts/hal-classify.py "$EV/service-index.tsv"        > "$EV/service-table.md"

echo "== 3. assemble document =="
cat "$EV/head-sections.md" "$EV/service-table.md" "$EV/tail-sections.md" > HAL-INVENTORY.md

echo "== 4. refresh stats block =="
bash scripts/hal-stats.sh "$TREE" "$EV/tier-counts.txt" > "$EV/stats.tsv"
python3 scripts/update-hal-stats-block.py HAL-INVENTORY.md < "$EV/stats.tsv"

echo "== 5. hashes =="
( cd "$EV" && sha256sum vendor-extract.tsv service-index.tsv service-tiers.tsv \
      service-table.md init-triggers.txt seccomp-audit.txt rc-audit.txt stats.tsv \
      head-sections.md tail-sections.md > SHA256SUMS )

python3 - <<'PY'
d = open("HAL-INVENTORY.md", encoding="utf-8").read()
print("HAL-INVENTORY.md: valid utf-8, %d lines" % len(d.splitlines()))
print(open("evidence/hal-inventory-2026-11-30/tier-counts.txt", encoding="utf-8").read().strip())
PY
