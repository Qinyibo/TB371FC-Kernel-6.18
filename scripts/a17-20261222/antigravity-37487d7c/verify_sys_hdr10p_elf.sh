#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p
BASE_IMG=/mnt/e/TB371FC-Recovered-20261217/system_a.img
NEW_SF=$OUT/surfaceflinger
test -f "$NEW_SF"
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/sfelf.XXXXXX)
trap 'cd /; umount "$TMP/old" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/old"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$BASE_IMG" "$TMP/old"
OLD_SF="$TMP/old/system/bin/surfaceflinger"
echo "=== SIZES & SHA256 ==="
ls -la "$OLD_SF" "$NEW_SF"
sha256sum "$OLD_SF" "$NEW_SF"

# Use chroot readelf/llvm-readelf (or python/wsl host readelf)
READELF=$(command -v readelf || true)
if [ -n "$READELF" ]; then
    "$READELF" -d "$OLD_SF" | grep NEEDED | awk '{print $5}' | sort > "$TMP/old_need"
    "$READELF" -d "$NEW_SF" | grep NEEDED | awk '{print $5}' | sort > "$TMP/new_need"
    echo "=== NEEDED DIFF ==="
    diff -u "$TMP/old_need" "$TMP/new_need" && echo "NEEDED_IDENTICAL"
    "$READELF" -lW "$NEW_SF" | grep LOAD
    "$READELF" -h "$NEW_SF" | grep -E 'Machine:|Class:|Type:'
    "$READELF" --dyn-syms -W "$OLD_SF" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/old_und"
    "$READELF" --dyn-syms -W "$NEW_SF" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/new_und"
    echo "OLD_UND=$(wc -l < "$TMP/old_und") NEW_UND=$(wc -l < "$TMP/new_und")"
    echo "=== NEW UNRESOLVED DIFF ==="
    diff -u "$TMP/old_und" "$TMP/new_und" && echo "UND_SYMS_IDENTICAL"
else
    echo "NO_HOST_READELF"
fi
echo "=== ST2094-40 MARKERS IN NEW_SF ==="
strings "$NEW_SF" | grep -E 'in_libtonemap_hdr10pLut|in_libtonemap_hdr10pEnabled|in_libtonemap_hdr10pPeakPQ|libtonemap_SampleHdr10pLut' | sort -u
echo "ELF_VERIFY_DONE"
