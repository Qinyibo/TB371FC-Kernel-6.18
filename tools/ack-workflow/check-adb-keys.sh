#!/bin/sh
# Look for adb key seeding / adbd configuration inside the 090 payload initramfs.
GZ=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-090-dpu-fix3/initramfs.cpio.gz
d=$(mktemp -d)
cd "$d" || exit 1
zcat "$GZ" | cpio -id --quiet 2>/dev/null
echo "== members =="
ls -1
echo
echo "== grep adb_keys / adb.secure / adbd =="
grep -rn "adb_keys\|adb.secure\|adbd\|ADB_VENDOR\|adbkey" . 2>/dev/null | head -30
echo
echo "== any adb key material =="
find . -type f | while read -r f; do
    if grep -q "AAAA" "$f" 2>/dev/null; then echo "possible key file: $f"; fi
done
cd /
rm -rf "$d"
