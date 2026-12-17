#!/bin/bash
# Rebuild the committed candidate and run the whole offline verification suite,
# writing a transcript that can be committed as evidence.
# Nothing here touches a device or writes to the vendor tree.
set -uo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
OUT=evidence/min-boot-selftest-2026-11-30
mkdir -p "$OUT"
LOG="$OUT/transcript.txt"
: > "$LOG"

{
  echo "tb371fc C-line offline verification"
  echo "host time : $(date -Is)"
  echo "vendor    : /var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree (read-only)"
  echo
} >> "$LOG"

echo "### 1. regenerate inventory artifacts" >> "$LOG"
bash scripts/regen-hal-inventory.sh >> "$LOG" 2>&1;              r1=$?

echo >> "$LOG"; echo "### 2. rebuild the committed candidate" >> "$LOG"
rm -rf candidates/tb371fc-min-boot-min-a
bash scripts/gen-min-boot-overlay.sh --tree /var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree \
     --list configs/tb371fc-min-boot-min-a.list \
     --out candidates/tb371fc-min-boot-min-a >> "$LOG" 2>&1;     r2=$?

echo >> "$LOG"; echo "### 3. stats consistency" >> "$LOG"
bash scripts/check-hal-stats.sh >> "$LOG" 2>&1;                   r3=$?

echo >> "$LOG"; echo "### 4. candidate self-test" >> "$LOG"
bash scripts/test-min-boot-candidate.sh >> "$LOG" 2>&1;           r4=$?

echo >> "$LOG"; echo "### 5. negative tests" >> "$LOG"
bash scripts/test-min-boot-negative.sh >> "$LOG" 2>&1;            r5=$?

echo >> "$LOG"
{
  echo "### summary"
  printf 'regen inventory    %s\n' "$([ $r1 -eq 0 ] && echo PASS || echo FAIL)"
  printf 'rebuild candidate  %s\n' "$([ $r2 -eq 0 ] && echo PASS || echo FAIL)"
  printf 'check-hal-stats    %s\n' "$([ $r3 -eq 0 ] && echo PASS || echo FAIL)"
  printf 'candidate harness  %s\n' "$([ $r4 -eq 0 ] && echo PASS || echo FAIL)"
  printf 'negative tests     %s\n' "$([ $r5 -eq 0 ] && echo PASS || echo FAIL)"
} | tee -a "$LOG"

[ $((r1 + r2 + r3 + r4 + r5)) -eq 0 ]
