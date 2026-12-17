#!/bin/bash
set -u
B=/var/tmp/tb371fc-los23-local-20261128
W=/tmp/chk100
rm -rf "$W"; mkdir -p "$W"; cd "$W"
gzip -dc "$B/local-test-100-dmesgreplay/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
echo "=== init size ==="
wc -l init
echo "=== syntax check (dash) ==="
if command -v dash >/dev/null 2>&1; then dash -n init && echo 'SYNTAX OK (dash)'; else sh -n init && echo 'SYNTAX OK (sh)'; fi
echo
echo "=== inserted block ==="
grep -n -B2 -A6 'replay the kernel ring buffer' init || echo '(block missing)'
echo
echo "=== compare with 099 init ==="
rm -rf /tmp/chk099; mkdir -p /tmp/chk099; cd /tmp/chk099
gzip -dc "$B/local-test-099-markers/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
diff -u /tmp/chk099/init "$W/init" | head -30
