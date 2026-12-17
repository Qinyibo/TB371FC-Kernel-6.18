#!/bin/bash
set -u
D=/var/tmp/tb371fc-los23-local-20261128/local-test-094-wdt-clamp
echo "=== 094 dir tree (2 levels) ==="
ls -la "$D" 2>&1
echo
echo "=== payload ==="
ls -la "$D/payload" 2>&1
echo
echo "=== initramfs-ish files ==="
find "$D" -maxdepth 2 \( -name '*.cpio*' -o -name '*initramfs*' -o -name '*ramdisk*' \) -printf '%p  %s\n' 2>/dev/null
echo
echo "=== pack/verify helper scripts ==="
find / -maxdepth 8 -name 'los23-pack-sd-init-contrast.sh' -o -maxdepth 8 -name 'build-tb371fc-r108-recovery-load-check.sh' -o -maxdepth 8 -name 'extract-tb371fc-qemu-inputs.py' 2>/dev/null | head -10
