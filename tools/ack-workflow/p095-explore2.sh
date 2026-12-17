#!/bin/bash
set -u
D=/var/tmp/tb371fc-los23-local-20261128/local-test-094-wdt-clamp
echo "=== 094 dir ==="
ls -la "$D" 2>&1
echo
echo "=== payload ==="
ls -la "$D/payload" 2>&1
echo
echo "=== script locations (narrow) ==="
for p in /root /var/tmp /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4; do
  find "$p" -maxdepth 9 \( -name 'los23-pack-sd-init-contrast.sh' -o -name 'build-tb371fc-r108-recovery-load-check.sh' -o -name 'extract-tb371fc-qemu-inputs.py' \) 2>/dev/null
done | head -12
