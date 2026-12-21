#!/usr/bin/env bash
set -euo pipefail
ROOT=/mnt/e/TB371FC-Repair-1219
echo "=== CHECK WSL CHROOT & AOSP ==="
ls -d /var/lib/chroot* /root/* /home/* 2>/dev/null || true
find / -maxdepth 3 -name "tb371fc" 2>/dev/null | head -n 10 || true
echo "=== CHECK E: V08 & PERF ==="
ls -la "$ROOT/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/"
cat "$ROOT/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/SHA256SUMS"
echo "=== CHECK SYSTEM s02 ==="
cat "$ROOT/live-1221-01a2965a-r6/system-media32-hdr10p2/SHA256SUMS"
echo "=== CHECK AOSP KEY & TOOLS ==="
ls -la /tmp/*.sh /tmp/*.ninja 2>/dev/null | head -n 20 || true
