#!/bin/sh
GZ=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-090-dpu-fix3/initramfs.cpio.gz
d=$(mktemp -d)
cd "$d" || exit 1
zcat "$GZ" | cpio -id --quiet init 2>/dev/null
if [ ! -f init ]; then echo "NO INIT IN PAYLOAD"; exit 1; fi
echo "init sha256: $(sha256sum init | cut -d' ' -f1)"
echo "init size:   $(stat -c %s init)"
echo "--- class lines ---"
grep -n 'bDeviceClass\|bDeviceSubClass\|bDeviceProtocol' init
echo "--- handoff hold ---"
grep -n 'HANDOFF_HOLD' init || echo "(no HANDOFF_HOLD)"
cd /
rm -rf "$d"
