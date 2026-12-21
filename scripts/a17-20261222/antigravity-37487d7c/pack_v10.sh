#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
BASE=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-67d04f1d.img
BASE_SHA=67d04f1d3dd90ade7c9520c5f03f259766463df2ee465bdee268fc0db54f382b
RAW_EGL=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa/libEGL_mesa-rgb10-25.2.8.so
RAW_EGL_SHA=20753e06cda9a6ce967aa2b399b3f17235777d03facc43534fa7df6bbab721bc
OUT_DIR=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
echo "$RAW_EGL_SHA  $RAW_EGL" | sha256sum -c -
mkdir -p "$OUT_DIR"

# Strip debug_info cleanly inside Ubuntu chroot using NDK r30 llvm-strip
tmp=$(mktemp -d /var/tmp/v10pack.XXXXXX)
trap 'cd /; umount "$tmp/new" 2>/dev/null || true; umount "$tmp/staging/lib64/egl/libEGL_mesa.so" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT

cp "$RAW_EGL" "$tmp/new_egl"
unshare -m sh -c "
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
cp '$tmp/new_egl' /var/tmp/gpu17-1221-fc-r5/s_egl.so
chroot /var/tmp/role47-01a293b9/ubuntu env LD_LIBRARY_PATH=/tmp/tools /tmp/tools/llvm-strip --strip-debug /tmp/s_egl.so
cp /var/tmp/gpu17-1221-fc-r5/s_egl.so '$tmp/new_egl'
rm -f /var/tmp/gpu17-1221-fc-r5/s_egl.so
"
NEW_EGL_SHA=$(sha256sum "$tmp/new_egl" | cut -c1-64)
echo "STRIPPED_EGL size=$(stat -c %s "$tmp/new_egl") sha256=$NEW_EGL_SHA"
readelf -lW "$tmp/new_egl" | grep LOAD
cp "$tmp/new_egl" "$OUT_DIR/libEGL_mesa.so"
echo "$NEW_EGL_SHA  libEGL_mesa.so" > "$OUT_DIR/EGL.SHA256SUMS"

cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

chmod --reference=old/lib64/egl/libEGL_mesa.so new_egl
chown --reference=old/lib64/egl/libEGL_mesa.so new_egl
SEL=$(getfattr --only-values -n security.selinux old/lib64/egl/libEGL_mesa.so | tr -d '\000')
echo "ORIG_SEL=$SEL"
setfattr -n security.selinux -v "$SEL" new_egl
touch -d "@$SOURCE_DATE_EPOCH" new_egl
mount --bind new_egl staging/lib64/egl/libEGL_mesa.so

check_v10() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib
def walk_meta(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in (['.']+dns+fns if dp==root else dns+fns):
            p = os.path.join(dp, name); rel = os.path.relpath(p, root); st = os.lstat(p)
            try: sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61: sel = None
                else: raise
            d = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p,'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, d)
    return out
a, b = walk_meta(sys.argv[1]), walk_meta(sys.argv[2])
want = ['lib64/egl/libEGL_mesa.so']
assert set(a) == set(b) and len(b) == 698
diffs = sorted(k for k in a if a[k] != b[k])
assert diffs == want, f'unexpected diffs: {diffs[:10]}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in b.values())
assert b[want[0]][:4] == a[want[0]][:4]
print(f'V10_TREE_OK entries=698 unlabeled=0 sel={b[want[0]][3]} diffs={diffs}')
PY
}

check_v10 old staging
VUUID=37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v1.img staging > v1.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v2.img staging > v2.log 2>&1
cmp v1.img v2.img
"$EROFS/fsck/fsck.erofs" --extract v1.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v1.img new
check_v10 old new
cmp new/lib64/egl/libEGL_mesa.so "$OUT_DIR/libEGL_mesa.so"
umount new; umount staging/lib64/egl/libEGL_mesa.so; umount staging; umount old

sz=$(stat -c %s v1.img); test "$((sz % 4096))" -eq 0 && test "$sz" -le 580661248
hs=$(sha256sum v1.img | cut -c1-64)
nm=vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-$(echo "$hs" | cut -c1-8).img
cp v1.img "$OUT_DIR/$nm"; cmp v1.img "$OUT_DIR/$nm"
echo "$hs  $nm" > "$OUT_DIR/SHA256SUMS"
echo "V10_PACKED $nm size=$sz sha256=$hs egl_sha256=$NEW_EGL_SHA"
