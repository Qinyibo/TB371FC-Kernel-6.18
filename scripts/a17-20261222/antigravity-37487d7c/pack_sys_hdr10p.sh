#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Recovered-20261217/system_a.img
BASE_SHA=c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf
NEW_SF=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/surfaceflinger
OUT_DIR=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$NEW_SF"
mkdir -p "$OUT_DIR"

tmp=$(mktemp -d /var/tmp/syshdr10p.XXXXXX)
trap 'cd /; umount "$tmp/new" 2>/dev/null || true; umount "$tmp/staging/system/bin/surfaceflinger" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp "$NEW_SF" new_sf
chmod --reference=old/system/bin/surfaceflinger new_sf
chown --reference=old/system/bin/surfaceflinger new_sf
SF_SEL=$(getfattr --only-values -n security.selinux old/system/bin/surfaceflinger | tr -d '\000')
setfattr -n security.selinux -v "$SF_SEL" new_sf
touch -d "@$SOURCE_DATE_EPOCH" new_sf
mount --bind new_sf staging/system/bin/surfaceflinger

check_sys() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib
def walk_meta(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in (['.'] + dns + fns if dp == root else dns + fns):
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            try:
                sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61:
                    sel = None
                else:
                    raise
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new), (len(old), len(new))
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['system/bin/surfaceflinger'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 4415, f'entries={len(new)}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
assert new['system/bin/surfaceflinger'][3] == old['system/bin/surfaceflinger'][3] and new['system/bin/surfaceflinger'][3] is not None
print('SYS_HDR10P_TREE_VERIFIED entries=4415 unlabeled=0 diffs=', diffs)
PY
}

check_sys old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 sys1.img staging > sys1.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 sys2.img staging > sys2.log 2>&1
cmp sys1.img sys2.img
"$EROFS/fsck/fsck.erofs" --extract sys1.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec sys1.img new
check_sys old new
cmp new/system/bin/surfaceflinger "$NEW_SF"
umount new
umount staging/system/bin/surfaceflinger
umount staging
umount old

sz=$(stat -c %s sys1.img)
test "$((sz % 4096))" -eq 0
test "$sz" -le 1330266112
hs=$(sha256sum sys1.img | cut -c1-64)
nm=system-MEDIA32-HDR10P-$(echo "$hs" | cut -c1-8).img
cp sys1.img "$OUT_DIR/$nm"; cmp sys1.img "$OUT_DIR/$nm"
echo "$hs  $nm" > "$OUT_DIR/SHA256SUMS"
echo "SYS_HDR10P_PACKED $nm size=$sz sha256=$hs"
