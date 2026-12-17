#!/bin/sh
# Extract the DPU frame-done timeout code paths for test-090 analysis.
SRC=/var/tmp/tb371fc-overnight-20261128/full/source/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c
OUT=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/evidence/los23/test-090-dpu
mkdir -p "$OUT"
F="$OUT/dpu_encoder-timeout-excerpts.txt"
: > "$F"

echo "== file ==" >> "$F"
ls -l "$SRC" >> "$F" 2>&1
sha256sum "$SRC" >> "$F" 2>&1

echo >> "$F"
echo "== all frame_done_timeout references ==" >> "$F"
grep -n "frame_done_timeout" "$SRC" >> "$F" 2>&1

echo >> "$F"
echo "== 1320-1350 (reset counter) ==" >> "$F"
sed -n '1320,1350p' "$SRC" >> "$F"

echo >> "$F"
echo "== 1400-1440 (frame done callback) ==" >> "$F"
sed -n '1400,1440p' "$SRC" >> "$F"

echo >> "$F"
echo "== 1570-1620 (commit / arm timer) ==" >> "$F"
sed -n '1570,1620p' "$SRC" >> "$F"

echo >> "$F"
echo "== 2690-2760 (timeout handler) ==" >> "$F"
sed -n '2690,2760p' "$SRC" >> "$F"

echo >> "$F"
echo "== 2760-2820 (after the handler) ==" >> "$F"
sed -n '2760,2820p' "$SRC" >> "$F"

echo >> "$F"
echo "== encoder timer setup / del_timer ==" >> "$F"
grep -n "frame_done_timer\|del_timer\|mod_timer\|timer_setup" "$SRC" >> "$F" 2>&1

echo >> "$F"
echo "== source tree git ==" >> "$F"
cd /var/tmp/tb371fc-overnight-20261128/full/source 2>/dev/null && git log --oneline -3 >> "$F" 2>&1
git status --porcelain 2>/dev/null | head -10 >> "$F" 2>&1

echo DONE >> "$F"
