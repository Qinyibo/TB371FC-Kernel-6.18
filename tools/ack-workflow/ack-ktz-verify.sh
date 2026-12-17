#!/bin/bash
set -u
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
echo "=== where is the .ko ==="
find "$SRC/drivers/video/backlight" "$OUT/drivers/video/backlight" -name 'tb371fc-ktz8866*' -maxdepth 1 -printf '%p  %s bytes\n' 2>/dev/null
echo
KO="$SRC/drivers/video/backlight/tb371fc-ktz8866.ko"
echo "=== verify src-tree .ko ==="
ls -l "$KO" 2>&1
sha256sum "$KO" 2>/dev/null
strings "$KO" 2>/dev/null | grep -m1 vermagic
echo "-- modinfo --"
modinfo "$KO" 2>/dev/null | sed -n '1,10p'
echo "-- undefined symbols --"
nm -u "$KO" 2>/dev/null
echo
echo "=== kernel Image vermagic reference ==="
strings /var/tmp/ack-61865-build/out/vmlinux 2>/dev/null | grep -m1 'Linux version'
