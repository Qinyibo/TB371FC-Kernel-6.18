#!/bin/sh
# Build the upstream ACK 6.18.65 Image out-of-tree with the migrated 082 config.
# Source stays untouched; everything lands in /var/tmp/ack-61865-build.
set -u
SRC=/var/tmp/tb371fc-ack17-lts-c22205f/source-clean
BASE=/var/tmp/ack-61865-build
OUT=$BASE/out
LOG=$BASE/build.log
CONFIG=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/.config
JOBS=${JOBS:-16}

mkdir -p "$OUT"
: > "$LOG"

echo "== preflight ==" >> "$LOG"
date >> "$LOG"
df -h /var/tmp >> "$LOG" 2>&1
echo "jobs=$JOBS" >> "$LOG"
ls -l "$SRC" | head -3 >> "$LOG" 2>&1
test -d "$SRC" || { echo "SOURCE MISSING" >> "$LOG"; exit 1; }
test -f "$CONFIG" || { echo "CONFIG MISSING: $CONFIG" >> "$LOG"; exit 1; }

cp -f "$CONFIG" "$OUT/.config" || exit 1
echo "config copied: $(sha256sum "$OUT/.config" | cut -d' ' -f1)" >> "$LOG"

export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64
export LLVM=1
export LLVM_IAS=1
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
export KBUILD_BUILD_USER=tb371fc
export KBUILD_BUILD_HOST=ack61865

cd "$SRC" || exit 1

echo "== olddefconfig ==" >> "$LOG"
make O="$OUT" olddefconfig >> "$LOG" 2>&1
echo "olddefconfig rc=$?" >> "$LOG"

echo "== make Image ==" >> "$LOG"
start=$(date +%s)
make O="$OUT" -j"$JOBS" Image >> "$LOG" 2>&1
rc=$?
end=$(date +%s)
echo "make rc=$rc elapsed=$((end-start))s" >> "$LOG"

echo "== artifacts ==" >> "$LOG"
ls -l "$OUT/arch/arm64/boot/Image" "$OUT/vmlinux" 2>&1 >> "$LOG"
sha256sum "$OUT/arch/arm64/boot/Image" >> "$LOG" 2>&1
echo "== modules ==" >> "$LOG"
make O="$OUT" -j"$JOBS" modules >> "$LOG" 2>&1
echo "modules rc=$?" >> "$LOG"
ls "$OUT"/*.ko 2>/dev/null | head -5 >> "$LOG" 2>&1
echo DONE >> "$LOG"
