#!/bin/sh
# Verify the W38 candidate: hash, embedded payload init class, and which vendor
# sha the stage-1 expects.
set -u
C=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16
IMG=$C/local-test-090-dpu-fix3/tb371fc-android16-firststage.img
OUT=$C/../work/offline/wt-review/evidence/los23/test-090-dpu
mkdir -p "$OUT"
LOG="$OUT/w38-verify.txt"
: > "$LOG"

echo "== candidate ==" >> "$LOG"
ls -l "$IMG" >> "$LOG" 2>&1
sha256sum "$IMG" >> "$LOG" 2>&1

work=$(mktemp -d)
python3 -B /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py --boot_img "$IMG" --out "$work" >> "$LOG" 2>&1
echo "unpack rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== outer ramdisk members ==" >> "$LOG"
mkdir "$work/rd"
( cd "$work/rd" && zcat ../ramdisk | cpio -it 2>/dev/null | sort ) >> "$LOG" 2>&1

echo >> "$LOG"
echo "== which vendor sha does stage-1 expect? ==" >> "$LOG"
( cd "$work/rd" && zcat ../ramdisk | cpio -id --quiet 2>/dev/null )
grep -rl 'ea088ba9\|3c51c02d' "$work/rd" >> "$LOG" 2>&1
for f in $(grep -rl 'ea088ba9\|3c51c02d' "$work/rd" 2>/dev/null); do
    echo "--- $f ---" >> "$LOG"
    grep -o 'ea088ba9[0-9a-f]*\|3c51c02d[0-9a-f]*' "$f" | sort -u >> "$LOG" 2>&1
    grep -o 'vendor 5[0-9]* [0-9]* [0-9a-f]*' "$f" | head -5 >> "$LOG" 2>&1
done

echo >> "$LOG"
echo "== embedded stage-2 init class ==" >> "$LOG"
if [ -f "$work/rd/payload/initramfs.cpio.gz" ]; then
    d2=$(mktemp -d)
    ( cd "$d2" && zcat "$work/rd/payload/initramfs.cpio.gz" | cpio -id --quiet init 2>/dev/null )
    if [ -f "$d2/init" ]; then
        echo "init sha256: $(sha256sum "$d2/init" | cut -d' ' -f1)  size=$(stat -c %s "$d2/init")" >> "$LOG"
        grep -n 'bDeviceClass\|bDeviceProtocol' "$d2/init" >> "$LOG" 2>&1
        grep -n 'HANDOFF_HOLD' "$d2/init" >> "$LOG" 2>&1
    fi
    rm -rf "$d2"
fi

echo >> "$LOG"
echo "== embedded payload Image / cmdline ==" >> "$LOG"
if [ -f "$work/rd/payload/Image" ]; then
    sha256sum "$work/rd/payload/Image" >> "$LOG" 2>&1
fi
if [ -f "$work/rd/payload/cmdline" ]; then
    grep -o 'audit=[0-9]*\|maxcpus=[0-9]*' "$work/rd/payload/cmdline" >> "$LOG" 2>&1
    echo "(no match above means audit/maxcpus not set)" >> "$LOG"
fi

rm -rf "$work"
echo DONE >> "$LOG"
