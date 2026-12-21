#!/bin/bash
set -u
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/module-ktz8866-link.log
: > "$LOG"
exec >> "$LOG" 2>&1

export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$SRC" || exit 1

echo "== link module =="
make O="$OUT" -j16 M=drivers/video/backlight modules 2>&1 | tail -20
echo "rc=${PIPESTATUS[0]}"

KO="$OUT/drivers/video/backlight/tb371fc-ktz8866.ko"
echo
echo "== verify =="
ls -l "$KO"
sha256sum "$KO"
strings "$KO" | grep -m1 vermagic
echo "-- depends --"
modinfo "$KO" 2>/dev/null | sed -n '1,12p'
echo "-- undefined symbols --"
nm -u "$KO" 2>/dev/null | head -20
echo DONE
