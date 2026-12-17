#!/bin/sh
# Independent verification of the final test-082 vendor + recovery pair.
set -u
TRANSPORT=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag-vendor
OUTDIR=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-d-evidence/verify-082
mkdir -p "$OUTDIR"
LOG="$OUTDIR/independent-verify.txt"
: > "$LOG"

echo "== listed image-list ==" >> "$LOG"
cat "$TRANSPORT/image-list" >> "$LOG" 2>&1

want_size=$(awk '$1=="vendor"{print $2}' "$TRANSPORT/image-list")
want_sha=$(awk '$1=="vendor"{print $3}' "$TRANSPORT/image-list")

echo >> "$LOG"
echo "== vendor.gz on disk ==" >> "$LOG"
ls -l "$TRANSPORT/vendor.gz" >> "$LOG" 2>&1
actual_gz_size=$(stat -c %s "$TRANSPORT/vendor.gz")
echo "gz_size=$actual_gz_size  image-list_size=$want_size  match=$([ "$actual_gz_size" = "$want_size" ] && echo YES || echo NO)" >> "$LOG"

echo >> "$LOG"
echo "== decompress and hash the raw vendor ==" >> "$LOG"
rm -rf /var/tmp/verify-082-vendor.raw
gzip -dc "$TRANSPORT/vendor.gz" > /var/tmp/verify-082-vendor.raw 2>>"$LOG"
raw_size=$(stat -c %s /var/tmp/verify-082-vendor.raw)
raw_sha=$(sha256sum /var/tmp/verify-082-vendor.raw | awk '{print $1}')
echo "raw_size=$raw_size" >> "$LOG"
echo "raw_sha =$raw_sha" >> "$LOG"
echo "image-list sha=$want_sha  match=$([ "$raw_sha" = "$want_sha" ] && echo YES || echo NO)" >> "$LOG"

echo >> "$LOG"
echo "== erofs integrity ==" >> "$LOG"
fsck.erofs /var/tmp/verify-082-vendor.raw >> "$LOG" 2>&1
echo "fsck_rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== beacon files inside the image ==" >> "$LOG"
rm -rf /var/tmp/verify-082-ex
fsck.erofs --extract=/var/tmp/verify-082-ex /var/tmp/verify-082-vendor.raw >> "$LOG" 2>&1
echo "extract_rc=$?" >> "$LOG"
for f in bin/los23-diag-beacon.sh etc/init/tb371fc-diag-beacon.rc; do
    if [ -e "/var/tmp/verify-082-ex/$f" ]; then
        echo "PRESENT $f" >> "$LOG"
        ls -l "/var/tmp/verify-082-ex/$f" >> "$LOG" 2>&1
        sha256sum "/var/tmp/verify-082-ex/$f" >> "$LOG" 2>&1
    else
        echo "MISSING $f" >> "$LOG"
    fi
done

echo >> "$LOG"
echo "== the rc content ==" >> "$LOG"
cat /var/tmp/verify-082-ex/etc/init/tb371fc-diag-beacon.rc >> "$LOG" 2>&1

echo >> "$LOG"
echo "== autoconfig printk level inside the image ==" >> "$LOG"
grep -n "TB371FC_AUTOCONFIG" /var/tmp/verify-082-ex/bin/tb371fc-autoconfig.sh 2>/dev/null | head -5 >> "$LOG"
grep -c "<3>" /var/tmp/verify-082-ex/bin/tb371fc-autoconfig.sh 2>/dev/null | sed 's/^/level3_count=/' >> "$LOG"
grep -c "<6>" /var/tmp/verify-082-ex/bin/tb371fc-autoconfig.sh 2>/dev/null | sed 's/^/level6_count=/' >> "$LOG"
grep -n "awk '{print \$1}'" /var/tmp/verify-082-ex/bin/tb371fc-autoconfig.sh 2>/dev/null | head -3 >> "$LOG"

echo >> "$LOG"
echo "== beacon self-check of printk prefixes ==" >> "$LOG"
grep -o "<[0-9]>" /var/tmp/verify-082-ex/bin/los23-diag-beacon.sh 2>/dev/null | sort | uniq -c >> "$LOG"

echo DONE >> "$LOG"
rm -rf /var/tmp/verify-082-ex
