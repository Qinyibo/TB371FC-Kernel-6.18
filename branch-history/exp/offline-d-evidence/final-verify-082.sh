#!/bin/sh
# Verify the rebuilt test-082 vendor (129ae760...) before it goes to the card.
set -u
TRANSPORT=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag-vendor
CAND=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag
LOG=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-d-evidence/verify-082/final-verify.txt
: > "$LOG"

want=$(awk '$1=="vendor"{print $3}' "$CAND/image-list")
want_size=$(awk '$1=="vendor"{print $2}' "$CAND/image-list")

echo "== expected ==" >> "$LOG"
echo "vendor raw sha=$want" >> "$LOG"
gzip -dc "$TRANSPORT/vendor.gz" > /var/tmp/final-vendor.raw 2>>"$LOG"
raw_size=$(stat -c %s /var/tmp/final-vendor.raw)
raw_sha=$(sha256sum /var/tmp/final-vendor.raw | awk '{print $1}')
echo "vendor raw actual: size=$raw_size sha=$raw_sha" >> "$LOG"
echo "sha match=$([ "$raw_sha" = "$want" ] && echo YES || echo NO)" >> "$LOG"
echo "gz size=$(stat -c %s "$TRANSPORT/vendor.gz") listed=$want_size" >> "$LOG"

echo >> "$LOG"
echo "== erofs ==" >> "$LOG"
fsck.erofs /var/tmp/final-vendor.raw >> "$LOG" 2>&1
echo "fsck_rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== beacon files ==" >> "$LOG"
rm -rf /var/tmp/final-ex
fsck.erofs --extract=/var/tmp/final-ex /var/tmp/final-vendor.raw >> "$LOG" 2>&1
for f in bin/los23-diag-beacon.sh etc/init/tb371fc-diag-beacon.rc; do
    if [ -e "/var/tmp/final-ex/$f" ]; then
        echo "PRESENT $f" >> "$LOG"
        sha256sum "/var/tmp/final-ex/$f" >> "$LOG"
        ls -l "/var/tmp/final-ex/$f" >> "$LOG"
    else
        echo "MISSING $f" >> "$LOG"
    fi
done

echo >> "$LOG"
echo "== five graphics components (must be unchanged) ==" >> "$LOG"
for f in bin/hw/android.hardware.graphics.allocator-service.minigbm \
         lib64/hw/mapper.minigbm.so \
         lib64/egl/libEGL_mesa.so \
         lib64/egl/libGLESv2_mesa.so \
         lib64/egl/libgallium_dri.so; do
    if [ -e "/var/tmp/final-ex/$f" ]; then
        sha256sum "/var/tmp/final-ex/$f" >> "$LOG"
    else
        echo "MISSING $f" >> "$LOG"
    fi
done
echo "expect allocator 87ff17f358920db2a8389067b05a642dfff4783a1d86d48928b8ef105b3ff50e" >> "$LOG"
echo "expect mapper    7087d95fff0059afdaa1123b01832d7e3dc6451a54b9e84af1482bd065267cb0" >> "$LOG"
echo "expect EGL       c5463cf7dd5b3177a84ff1747ef360532e7969017346152f5e52b8973835eefd" >> "$LOG"
echo "expect GLESv2    789db2eee83306dcd78d376747dc791d5cdd4245d35dabbecfaeaf0524f5d348" >> "$LOG"
echo "expect gallium   b820d0bdf4f8603a0950699c163cb01a76fbfcf2dcfc72eb286647d0ed257404" >> "$LOG"

echo >> "$LOG"
echo "== beacon printk prefixes ==" >> "$LOG"
grep -o '<[0-9]>' /var/tmp/final-ex/bin/los23-diag-beacon.sh 2>/dev/null | sort | uniq -c >> "$LOG"

echo >> "$LOG"
echo "== TF path handling (mmcblk variants) ==" >> "$LOG"
grep -n 'mmcblk' /var/tmp/final-ex/bin/los23-diag-beacon.sh | head -12 >> "$LOG"

echo >> "$LOG"
echo "== watchdog ping parsing ==" >> "$LOG"
grep -n 'watchdog_ping' /var/tmp/final-ex/bin/los23-diag-beacon.sh | head -8 >> "$LOG"

echo >> "$LOG"
echo "== rc triggers ==" >> "$LOG"
grep -nE '^on |start tb371fc-diag-beacon' /var/tmp/final-ex/etc/init/tb371fc-diag-beacon.rc >> "$LOG"

echo DONE >> "$LOG"
rm -rf /var/tmp/final-ex
