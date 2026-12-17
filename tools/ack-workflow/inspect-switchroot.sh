#!/usr/bin/env bash
set -eu
B=/var/tmp/tb371fc-los23-local-20261128
W=/tmp/p106-init
rm -rf "$W"; mkdir -p "$W"; cd "$W"
gzip -dc "$B/local-test-105-pmfix-delay/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
echo "=== switch_root / rootfs handover section ==="
grep -n 'switch_root\|chroot\|pivot\|mount --move\|newroot\|/system' init | head -30
echo
echo "=== lines 250-340 ==="
sed -n '250,340p' init
