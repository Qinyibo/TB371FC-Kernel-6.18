#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Recovered-20261217/system_a.img
BASE_SHA=c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf
S02_GUI=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p/libgui.so
S03_SF=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-s03-s04/surfaceflinger
S04_HWUI=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-s03-s04/libhwui.so
OUT3=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p2-sf10
OUT4=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p2-sf10-hwui01

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$S02_GUI" && test -f "$S03_SF" && test -f "$S04_HWUI"
mkdir -p "$OUT3" "$OUT4"

pack_one() {
    mode=$1; outdir=$2; tag=$3
    tmp=$(mktemp -d /var/tmp/packsys.XXXXXX)
    mkdir -p "$tmp/old" "$tmp/staging" "$tmp/new"
    cp "$BASE" "$tmp/base.img"
    mount -t erofs -o loop,ro,nodev,nosuid,noexec "$tmp/base.img" "$tmp/old"
    mount -t erofs -o loop,ro,nodev,nosuid,noexec "$tmp/base.img" "$tmp/staging"

    prep_one() {
        src=$1; dst=$2; ref=$3
        cp "$src" "$dst"
        chmod --reference="$ref" "$dst"
        chown --reference="$ref" "$dst"
        sel=$(getfattr --only-values -n security.selinux "$ref" | tr -d '\000')
        setfattr -n security.selinux -v "$sel" "$dst"
        touch -d "@$SOURCE_DATE_EPOCH" "$dst"
    }
    prep_one "$S03_SF" "$tmp/new_sf" "$tmp/old/system/bin/surfaceflinger"
    prep_one "$S02_GUI" "$tmp/new_gui" "$tmp/old/system/lib64/libgui.so"
    mount --bind "$tmp/new_sf" "$tmp/staging/system/bin/surfaceflinger"
    mount --bind "$tmp/new_gui" "$tmp/staging/system/lib64/libgui.so"
    want="['system/bin/surfaceflinger', 'system/lib64/libgui.so']"
    if [ "$mode" = "s04" ]; then
        prep_one "$S04_HWUI" "$tmp/new_hwui" "$tmp/old/system/lib64/libhwui.so"
        mount --bind "$tmp/new_hwui" "$tmp/staging/system/lib64/libhwui.so"
        want="['system/bin/surfaceflinger', 'system/lib64/libgui.so', 'system/lib64/libhwui.so']"
    fi

    "$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 "$tmp/sys1.img" "$tmp/staging" > "$tmp/sys1.log" 2>&1
    "$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 "$tmp/sys2.img" "$tmp/staging" > "$tmp/sys2.log" 2>&1
    cmp "$tmp/sys1.img" "$tmp/sys2.img"
    "$EROFS/fsck/fsck.erofs" --extract "$tmp/sys1.img" >/dev/null
    mount -t erofs -o loop,ro,nodev,nosuid,noexec "$tmp/sys1.img" "$tmp/new"

    python3 - "$tmp/old" "$tmp/new" "$want" <<'PY'
import os, sys, hashlib, ast
def walk_meta(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in (['.'] + dns + fns if dp == root else dns + fns):
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            try: sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61: sel = None
                else: raise
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old, new = walk_meta(sys.argv[1]), walk_meta(sys.argv[2])
want = ast.literal_eval(sys.argv[3])
assert set(old) == set(new) and len(new) == 4415
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == want, f'diffs={diffs} want={want}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
for w in want:
    assert new[w][3] == old[w][3] and new[w][3] is not None
print(f'TREE_VERIFIED entries=4415 unlabeled=0 diffs={diffs}')
PY
    cmp "$tmp/new/system/bin/surfaceflinger" "$S03_SF"
    cmp "$tmp/new/system/lib64/libgui.so" "$S02_GUI"
    if [ "$mode" = "s04" ]; then
        cmp "$tmp/new/system/lib64/libhwui.so" "$S04_HWUI"
    fi
    umount "$tmp/new"
    if [ "$mode" = "s04" ]; then umount "$tmp/staging/system/lib64/libhwui.so"; fi
    umount "$tmp/staging/system/lib64/libgui.so"
    umount "$tmp/staging/system/bin/surfaceflinger"
    umount "$tmp/staging"
    umount "$tmp/old"

    sz=$(stat -c %s "$tmp/sys1.img")
    echo "$tag size=$sz limit=1330266112 headroom=$((1330266112 - sz))"
    test "$((sz % 4096))" -eq 0
    test "$sz" -le 1330266112
    hs=$(sha256sum "$tmp/sys1.img" | cut -c1-64)
    nm="system-${tag}-$(echo "$hs" | cut -c1-8).img"
    cp "$tmp/sys1.img" "$outdir/$nm"; cmp "$tmp/sys1.img" "$outdir/$nm"
    echo "$hs  $nm" > "$outdir/SHA256SUMS"
    echo "PACKED $nm size=$sz sha256=$hs"
    rm -rf "$tmp"
}

pack_one s03 "$OUT3" MEDIA32-HDR10P2-SF10
pack_one s04 "$OUT4" MEDIA32-HDR10P2-SF10-HWUI01
