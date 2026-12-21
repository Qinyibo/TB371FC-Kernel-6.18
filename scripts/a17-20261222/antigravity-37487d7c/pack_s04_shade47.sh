#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/var/tmp/role47-01a293b9/ubuntu/usr/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img
BASE_SHA=289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9
APK=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/sysui-joint/SystemUI-joint.apk
OUTS=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/s04-shade47

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$APK"
mkdir -p "$OUTS"

tmp=$(mktemp -d /var/tmp/s04pack.XXXXXX)
trap 'cd /; umount "$tmp/new4" 2>/dev/null || true; umount "$tmp/staging/system/system_ext/priv-app/SystemUI" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new4 tmp_ui
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

DIR_REL=system/system_ext/priv-app/SystemUI
cp -a "old/$DIR_REL/." tmp_ui/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux "old/$DIR_REL" | tr -d '\000')" tmp_ui
touch -r "old/$DIR_REL" tmp_ui
cp "$APK" tmp_ui/SystemUI.apk
chmod --reference="old/$DIR_REL/SystemUI.apk" tmp_ui/SystemUI.apk
chown --reference="old/$DIR_REL/SystemUI.apk" tmp_ui/SystemUI.apk
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux "old/$DIR_REL/SystemUI.apk" | tr -d '\000')" tmp_ui/SystemUI.apk
touch -d "@$SOURCE_DATE_EPOCH" tmp_ui/SystemUI.apk
mount --bind tmp_ui "staging/$DIR_REL"

check_s04() {
    python3 - "$1" "$2" <<'PY'
import errno, os, sys, hashlib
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
                if e.errno == errno.ENODATA:
                    sel = None
                else:
                    raise
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['system/system_ext/priv-app/SystemUI/SystemUI.apk'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 4415
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
print('S04_TREE_VERIFIED entries=4415 unlabeled=0 diffs=', diffs)
PY
}

check_s04 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 s04.img staging > s04.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U d392d8bb-6c67-58f7-b0b2-091ad46c5bc2 -zlz4hc,12 s04rep.img staging > s04rep.log 2>&1
cmp s04.img s04rep.img
"$EROFS/fsck/fsck.erofs" --extract s04.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec s04.img new4
check_s04 old new4
cmp "new4/$DIR_REL/SystemUI.apk" "$APK"
umount new4
umount "staging/$DIR_REL"
umount staging
umount old

ss=$(stat -c %s s04.img); test "$ss" -le 1330266112 && test "$((ss % 4096))" -eq 0
hs=$(sha256sum s04.img | cut -c1-64)
ns=system-S04-SHADE47-$(echo "$hs" | cut -c1-8).img
cp s04.img "$OUTS/$ns"; cmp s04.img "$OUTS/$ns"
echo "$hs  $ns" > "$OUTS/SHA256SUMS"
echo "S04_PACKED $ns size=$ss sha256=$hs"
