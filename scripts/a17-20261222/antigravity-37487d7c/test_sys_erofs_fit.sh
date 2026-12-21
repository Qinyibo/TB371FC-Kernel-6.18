#!/bin/sh
set -eu
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Recovered-20261217/system_a.img
"$EROFS/dump/dump.erofs" -s "$BASE"
echo "=== SAMPLE INODE ==="
"$EROFS/dump/dump.erofs" --path=/system/bin/surfaceflinger "$BASE" | head -n 25
echo "=== MKFS HELP ==="
"$EROFS/mkfs/mkfs.erofs" --help 2>&1 | grep -i -E 'compress|-z|-C|dedupe|frag|pad' | head -n 30
echo "=== TEST lz4hc,12 ==="
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/syssz.XXXXXX)
trap 'cd /; umount "$TMP/staging/system/bin/surfaceflinger" 2>/dev/null || true; umount "$TMP/staging" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/staging"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$BASE" "$TMP/staging"
NEW_SF=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/surfaceflinger
cp "$NEW_SF" "$TMP/new_sf"
chmod --reference="$TMP/staging/system/bin/surfaceflinger" "$TMP/new_sf"
chown --reference="$TMP/staging/system/bin/surfaceflinger" "$TMP/new_sf"
SF_SEL=$(getfattr --only-values -n security.selinux "$TMP/staging/system/bin/surfaceflinger" | tr -d '\000')
setfattr -n security.selinux -v "$SF_SEL" "$TMP/new_sf"
touch -d "@1796963693" "$TMP/new_sf"
mount --bind "$TMP/new_sf" "$TMP/staging/system/bin/surfaceflinger"
"$EROFS/mkfs/mkfs.erofs" -T 1796963693 -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 "$TMP/s12.img" "$TMP/staging" > "$TMP/s12.log" 2>&1
stat -c '%s' "$TMP/s12.img"
"$EROFS/dump/dump.erofs" -s "$TMP/s12.img" | grep -E 'blocks|features|UUID|lz4'
