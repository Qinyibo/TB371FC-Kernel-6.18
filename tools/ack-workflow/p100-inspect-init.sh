#!/bin/bash
set -u
B=/var/tmp/tb371fc-los23-local-20261128
WORK=/tmp/p100-init
rm -rf "$WORK"; mkdir -p "$WORK"
cd "$WORK"
gzip -dc "$B/local-test-099-markers/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
echo "=== size of init ==="
wc -l init
echo
echo "=== lines mentioning relay / before-transfer / start-native ==="
grep -n 'relay-ready\|before-transfer\|^tb371fc_nmi_probe\|start_native\|probe()' init | head -20
echo
echo "=== first 40 lines ==="
sed -n '1,40p' init
