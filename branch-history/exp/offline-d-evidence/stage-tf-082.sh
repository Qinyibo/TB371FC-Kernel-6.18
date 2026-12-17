#!/bin/sh
# Stage the test-082 payload onto the TF card, matching what Stage-2 /init reads:
#   $sd_mount/TB371FC-LOS23/vendor-graphics-v2.raw
#   $sd_mount/TB371FC-LOS23/system.raw
#   $sd_mount/TB371FC-LOS23/data.gz
# The doc said "three .gz at the TF root", but init special-cases vendor to
# vendor-graphics-v2.raw and reads .raw for system, so this follows init.
set -u
TRANSPORT=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag-vendor
CAND=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag
DEST=/mnt/t/TB371FC-LOS23
LOG=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-d-evidence/verify-082/tf-stage.txt
: > "$LOG"

want_raw_sha=de0f47362d69bb4ebf9daae97984a10b491091d20f66754357f1da0694eed110

echo "== before ==" >> "$LOG"
ls -l "$DEST" >> "$LOG" 2>&1
df -h /mnt/t >> "$LOG" 2>&1

echo >> "$LOG"
echo "== keep the 081 R2 vendor as the rollback copy ==" >> "$LOG"
if [ -f "$DEST/vendor-graphics-v2.raw" ] && [ ! -f "$DEST/vendor-graphics-v2-081r2.raw" ]; then
    echo "saving current vendor-graphics-v2.raw -> vendor-graphics-v2-081r2.raw" >> "$LOG"
    cp -- "$DEST/vendor-graphics-v2.raw" "$DEST/vendor-graphics-v2-081r2.raw" 2>>"$LOG"
    echo "saved_rc=$?" >> "$LOG"
else
    echo "skip backup (missing source or backup already exists)" >> "$LOG"
fi

echo >> "$LOG"
echo "== decompress the new vendor onto the card ==" >> "$LOG"
gzip -dc "$TRANSPORT/vendor.gz" > "$DEST/vendor-graphics-v2.raw.new" 2>>"$LOG"
echo "gunzip_rc=$?" >> "$LOG"
actual=$(sha256sum "$DEST/vendor-graphics-v2.raw.new" | awk '{print $1}')
echo "new raw sha=$actual" >> "$LOG"
echo "want       =$want_raw_sha" >> "$LOG"
if [ "$actual" = "$want_raw_sha" ]; then
    mv -- "$DEST/vendor-graphics-v2.raw.new" "$DEST/vendor-graphics-v2.raw"
    echo "REPLACED vendor-graphics-v2.raw" >> "$LOG"
else
    rm -f -- "$DEST/vendor-graphics-v2.raw.new"
    echo "REFUSED: hash mismatch, old file left in place" >> "$LOG"
fi

echo >> "$LOG"
echo "== copy the image-list ==" >> "$LOG"
cp -- "$CAND/image-list" "$DEST/image-list" 2>>"$LOG"
echo "copy_rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== after ==" >> "$LOG"
ls -l "$DEST" >> "$LOG" 2>&1
echo >> "$LOG"
echo "== hashes of the three payload files actually on the card ==" >> "$LOG"
sha256sum "$DEST/vendor-graphics-v2.raw" "$DEST/system.raw" "$DEST/data.gz" >> "$LOG" 2>&1
echo "--- expected from image-list ---" >> "$LOG"
cat "$CAND/image-list" >> "$LOG"
df -h /mnt/t >> "$LOG" 2>&1
echo DONE >> "$LOG"
