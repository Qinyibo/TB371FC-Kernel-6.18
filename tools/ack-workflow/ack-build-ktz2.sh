#!/bin/bash
# Build the backlight module target properly (in-tree dir target forces syncconfig).
set -u
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/module-ktz8866-build2.log
: > "$LOG"
exec >> "$LOG" 2>&1

echo "== proof: stale auto.conf =="
grep -c 'BACKLIGHT_TB371FC_KTZ8866' "$OUT/include/config/auto.conf" 2>/dev/null || echo "0 (symbol absent from auto.conf)"

export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$SRC" || exit 1

echo
echo "== build drivers/video/backlight/ (in-tree target => syncconfig runs) =="
make O="$OUT" -j16 drivers/video/backlight/ 2>&1 | tail -30
echo "build rc=${PIPESTATUS[0]}"

echo
echo "== auto.conf after =="
grep -n 'BACKLIGHT_TB371FC_KTZ8866' "$OUT/include/config/auto.conf" || echo "(still absent)"

echo
echo "== verify .ko =="
KO="$OUT/drivers/video/backlight/tb371fc-ktz8866.ko"
ls -l "$KO" 2>&1
sha256sum "$KO" 2>/dev/null
strings "$KO" 2>/dev/null | grep -m1 vermagic
echo "-- undefined symbols (should be resolvable by the kernel) --"
modinfo "$KO" 2>/dev/null | head -8
echo DONE
