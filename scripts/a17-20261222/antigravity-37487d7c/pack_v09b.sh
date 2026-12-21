#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
BASE=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
NEW_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09b-overlay/TB371FCFramework.apk
OUT_DIR=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

VUUID=37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f
tmp=$(mktemp -d /var/tmp/v09bpack.XXXXXX)
trap 'cd /; umount "$tmp/new" 2>/dev/null || true; umount "$tmp/staging/overlay/TB371FCFramework.apk" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp "$NEW_APK" new_apk
chmod --reference=old/overlay/TB371FCFramework.apk new_apk
chown --reference=old/overlay/TB371FCFramework.apk new_apk
SEL=$(getfattr --only-values -n security.selinux old/overlay/TB371FCFramework.apk | tr -d '\000')
setfattr -n security.selinux -v "$SEL" new_apk
touch -d "@$SOURCE_DATE_EPOCH" new_apk
mount --bind new_apk staging/overlay/TB371FCFramework.apk

"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v1.img staging > v1.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v2.img staging > v2.log 2>&1
cmp v1.img v2.img
"$EROFS/fsck/fsck.erofs" --extract v1.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v1.img new
cmp new/overlay/TB371FCFramework.apk "$NEW_APK"
python3 - old new <<'PY'
import os, sys, hashlib
def walk_meta(r):
    out = {}
    for dp, dns, fns in os.walk(r):
        dns.sort(); fns.sort()
        for n in (['.']+dns+fns if dp==r else dns+fns):
            p = os.path.join(dp, n); rel = os.path.relpath(p, r); st = os.lstat(p)
            try: sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61: sel = None
                else: raise
            d = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p,'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, d)
    return out
a, b = walk_meta(sys.argv[1]), walk_meta(sys.argv[2])
diffs = sorted(k for k in a if a[k] != b[k])
assert set(a) == set(b) and len(b) == 698 and diffs == ['overlay/TB371FCFramework.apk']
assert all(v[3] is None or b'unlabeled' not in v[3] for v in b.values())
print('V09B_TREE_OK entries=698 unlabeled=0 diffs=', diffs)
PY
umount new; umount staging/overlay/TB371FCFramework.apk; umount staging; umount old
sz=$(stat -c %s v1.img); test "$((sz % 4096))" -eq 0 && test "$sz" -le 580661248
hs=$(sha256sum v1.img | cut -c1-64)
nm=vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-$(echo "$hs" | cut -c1-8).img
cp v1.img "$OUT_DIR/$nm"; cmp v1.img "$OUT_DIR/$nm"
echo "$hs  $nm" > "$OUT_DIR/SHA256SUMS"
apk_h=$(sha256sum "$NEW_APK" | cut -c1-64)
echo "$apk_h  TB371FCFramework.apk" > "$OUT_DIR/APK.SHA256SUMS"
cp "$NEW_APK" "$OUT_DIR/TB371FCFramework.apk"
echo "V09B_PACKED $nm size=$sz sha256=$hs apk_sha256=$apk_h"
