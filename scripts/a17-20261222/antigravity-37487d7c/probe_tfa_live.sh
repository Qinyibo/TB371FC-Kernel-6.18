#!/bin/sh
set -u
echo "=== Check snd-soc-tfa98xx module & DAI ==="
find /lib/modules /vendor/lib/modules -iname "*tfa*" 2>/dev/null || true
ls -la /sys/kernel/debug/asoc/TB371FCFirstTFA/ 2>/dev/null || true
cat /sys/kernel/debug/asoc/TB371FCFirstTFA/* 2>/dev/null | head -n 40 || true
