#!/bin/bash
# Negative test: the self-test must FAIL when the candidate is wrong, otherwise
# a green run means nothing.
#
#   A. list names a service the rc file does not declare  -> generator refuses
#   B. an overlay loses a non-target `on` action          -> semantics stage fails
#   C. an overlay equals its original                     -> structure stage fails
#   D. a backup file is missing                           -> structure stage fails
#
# Both run in /var/tmp scratch dirs; the vendor tree is only read.
set -uo pipefail
cd "$(dirname "$0")/.."
TREE=/var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree
SCRATCH=/var/tmp/tb371fc-min-boot-negative
rm -rf "$SCRATCH"; mkdir -p "$SCRATCH"
rc=0

echo "== A. bad list must be refused =="
{
  echo "# negative test"
  echo -e "wfdhdcphalservice\tetc/init/android.hardware.drm@1.1-service.wfdhdcp.rc"
  echo -e "this.service.does.not.exist\tetc/init/sxrd.rc"
} > "$SCRATCH/bad.list"
if bash scripts/gen-min-boot-overlay.sh --tree "$TREE" --list "$SCRATCH/bad.list" \
       --out "$SCRATCH/out-a" > "$SCRATCH/a.log" 2>&1; then
  echo "  FAIL  generator accepted a list naming a non-existent service"
  rc=1
else
  echo "  PASS  generator refused ($(grep -m1 -i 'refuse\|MISSING' "$SCRATCH/a.log" | sed 's/^ *//'))"
fi

echo
echo "== base candidate for B/C/D =="
bash scripts/gen-min-boot-overlay.sh --tree "$TREE" --list configs/tb371fc-min-boot-min-a.list \
     --out "$SCRATCH/base" > "$SCRATCH/base.log" 2>&1 || { echo "  FAIL  base generation failed"; exit 1; }
echo "  ok    generated 6-file candidate"

echo
echo "== B. overlay that drops a non-target on-action must fail semantics =="
cp -a "$SCRATCH/base" "$SCRATCH/out-b"
# qvrd_vndr.rc must keep `on boot -> chown ... vblankoffdelay`; delete that line.
sed -i '/vblankoffdelay/d' "$SCRATCH/out-b/overlay/etc/init/qvrd_vndr.rc"
if SCRATCH="$SCRATCH/hb" bash scripts/test-min-boot-candidate.sh \
       --candidate "$SCRATCH/out-b" > "$SCRATCH/b-harness.log" 2>&1; then
  echo "  FAIL  harness passed an overlay that lost a non-target action"
  rc=1
else
  echo "  PASS  harness rejected it ($(grep -m1 'on-block' "$SCRATCH/b-harness.log" | sed 's/^ *//'))"
fi

echo
echo "== C. overlay identical to the original must fail structure =="
cp -a "$SCRATCH/base" "$SCRATCH/out-c"
cp -f "$SCRATCH/out-c/backup/etc/init/sxrd.rc" "$SCRATCH/out-c/overlay/etc/init/sxrd.rc"
if SCRATCH="$SCRATCH/hc" bash scripts/test-min-boot-candidate.sh \
       --candidate "$SCRATCH/out-c" > "$SCRATCH/c-harness.log" 2>&1; then
  echo "  FAIL  harness passed an overlay that changed nothing"
  rc=1
else
  echo "  PASS  harness rejected it ($(grep -m1 'nothing was isolated' "$SCRATCH/c-harness.log" | sed 's/^ *//'))"
fi

echo
echo "== D. missing backup must fail structure =="
cp -a "$SCRATCH/base" "$SCRATCH/out-d"
rm -f "$SCRATCH/out-d/backup/etc/init/wfdvndservice.rc"
if SCRATCH="$SCRATCH/hd" bash scripts/test-min-boot-candidate.sh \
       --candidate "$SCRATCH/out-d" > "$SCRATCH/d-harness.log" 2>&1; then
  echo "  FAIL  harness passed a candidate with a missing backup file"
  rc=1
else
  echo "  PASS  harness rejected it ($(grep -m1 'backup rc count' "$SCRATCH/d-harness.log" | sed 's/^ *//'))"
fi

echo
echo "== E. target service still present must fail semantics =="
cp -a "$SCRATCH/base" "$SCRATCH/out-e"
# put the removed service line back as a live definition
cp -f "$SCRATCH/out-e/backup/etc/init/sxrd.rc" "$SCRATCH/out-e/overlay/etc/init/sxrd.rc"
echo "# [tb371fc-min-boot] removed service sxrd (forged marker)" >> "$SCRATCH/out-e/overlay/etc/init/sxrd.rc"
if SCRATCH="$SCRATCH/he" bash scripts/test-min-boot-candidate.sh \
       --candidate "$SCRATCH/out-e" > "$SCRATCH/e-harness.log" 2>&1; then
  echo "  FAIL  harness passed an overlay where the target service is still defined"
  rc=1
else
  echo "  PASS  harness rejected it ($(grep -m1 'is no longer defined\|nothing was isolated' "$SCRATCH/e-harness.log" | sed 's/^ *//'))"
fi

echo
if [ "$rc" -eq 0 ]; then echo "RESULT: PASS (5 negative checks)"; else echo "RESULT: FAIL"; fi
rm -rf "$SCRATCH"
exit "$rc"
