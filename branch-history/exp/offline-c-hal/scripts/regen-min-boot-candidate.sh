#!/bin/bash
# Regenerate the committed min-a candidate from the list, then refresh evidence
# hashes. Only reads the vendor tree.
set -euo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
TREE=/var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree

rm -rf candidates/tb371fc-min-boot-min-a
mkdir -p candidates
bash scripts/gen-min-boot-overlay.sh --tree "$TREE" \
     --list configs/tb371fc-min-boot-min-a.list \
     --out candidates/tb371fc-min-boot-min-a

echo
echo "== self-test =="
bash scripts/test-min-boot-candidate.sh | tail -3
