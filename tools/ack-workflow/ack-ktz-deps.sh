#!/bin/bash
OUT=/var/tmp/ack-61865-build/out
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== deps in out/.config ==="
grep -nE '^CONFIG_(I2C|BACKLIGHT_CLASS_DEVICE|BACKLIGHT_KTZ8866|BACKLIGHT_TB371FC_KTZ8866)\b' "$OUT/.config" || echo "(none of those are set)"
grep -nE 'CONFIG_(I2C|BACKLIGHT_CLASS_DEVICE)\b' "$OUT/.config" | head -20
echo
echo "=== what our driver #includes ==="
grep -nE '^#include' "$SRC/drivers/video/backlight/tb371fc-ktz8866.c"
echo
echo "=== our own tree Kconfig entry (reference) ==="
grep -n -A6 'config BACKLIGHT_TB371FC_KTZ8866' /var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source/drivers/video/backlight/Kconfig
echo
echo "=== ACK appended entry ==="
grep -n -A6 'config BACKLIGHT_TB371FC_KTZ8866' "$SRC/drivers/video/backlight/Kconfig"
echo
echo "=== does scripts/config exist? ==="
ls -l "$SRC/scripts/config" 2>&1
