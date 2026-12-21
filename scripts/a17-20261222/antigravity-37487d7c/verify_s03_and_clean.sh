#!/bin/sh
set -eu
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
SYS_OUT=$ROOT/sys-s03-s04
mkdir -p "$SYS_OUT"

# Clean leftover root-owned temp patches
rm -f "$L/tmp/st2094-40.patch" "$L/tmp/sf.patch" "$L/tmp/hwui.patch"
cp "$L/tmp/s03_surfaceflinger" "$SYS_OUT/surfaceflinger"
rm -f "$L/tmp/s03_surfaceflinger"
sha256sum "$SYS_OUT/surfaceflinger" > "$SYS_OUT/SF.SHA256SUMS"
cat "$SYS_OUT/SF.SHA256SUMS"

# Verify source trees are 100% restored clean
chroot "$L" /bin/bash -c '
set -e
echo "=== FN STATUS ==="
git -C /work/frameworks/native status --short | head -n 10
echo "=== FB STATUS ==="
git -C /work/frameworks/base status --short | head -n 10
test ! -e /work/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h && echo "ST2094_H_REMOVED_OK"
'

# Compare s03 surfaceflinger vs live s02 surfaceflinger
OLD="$ROOT/sys-hdr10p/surfaceflinger"
NEW="$SYS_OUT/surfaceflinger"
TMP=$(mktemp -d /var/tmp/s03abi.XXXXXX)
trap 'rm -rf "$TMP"' EXIT
readelf -d "$OLD" | grep NEEDED | awk '{print $5}' | sort > "$TMP/on"
readelf -d "$NEW" | grep NEEDED | awk '{print $5}' | sort > "$TMP/nn"
diff -u "$TMP/on" "$TMP/nn" && echo "S03_NEEDED_IDENTICAL"
readelf --dyn-syms -W "$OLD" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/ou"
readelf --dyn-syms -W "$NEW" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/nu"
echo "OLD_UND=$(wc -l < "$TMP/ou") NEW_UND=$(wc -l < "$TMP/nu")"
diff -u "$TMP/ou" "$TMP/nu" && echo "S03_UND_IDENTICAL" || true
readelf -lW "$NEW" | grep LOAD
ls -la "$OLD" "$NEW"

# Check if bindgen exists anywhere (outside D:) for s04 later
find "$L/work/prebuilts" "$L/work/out/host" -name 'bindgen' 2>/dev/null | head -n 10 || true
