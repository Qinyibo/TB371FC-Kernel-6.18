#!/bin/bash
set -u
OURSRC=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
echo "=== driver of_device_id compatibles ==="
grep -n -A8 'of_device_id' "$OURSRC/drivers/video/backlight/tb371fc-ktz8866.c" | head -30
echo
echo "=== driver module metadata ==="
grep -nE 'MODULE_(DEVICE_TABLE|DESCRIPTION|LICENSE)|\.name|compatible' "$OURSRC/drivers/video/backlight/tb371fc-ktz8866.c" | head -20
echo
echo "=== board.dtb candidates ==="
find /var/tmp -maxdepth 4 -name 'board*.dtb' -newermt '2026-11-30' 2>/dev/null | head
find /var/tmp/tb371fc-los23-local-20261128 -name 'board.dtb' 2>/dev/null | head
echo
echo "=== 095 work dir? ==="
ls -d /var/tmp/tb371fc-* 2>/dev/null
