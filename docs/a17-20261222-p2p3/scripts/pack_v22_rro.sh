#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=<PROJECT_ROOT>/live-1221-01a2965a-w08/v21-final/vendor-V21-MESA2633-ADPF2-0431f661.img
BASE_SHA=0431f661392da9dcd856f5fd8c8c9b8521d775039d7ce56515fd5f324782ebf3
APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/TB371FCFramework_v22.apk
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/v22-nolaunchblur

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$APK"
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v22pack.XXXXXX)
trap 'cd /; umount "$tmp/staging/overlay/TB371FCFramework.apk" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

d=overlay/TB371FCFramework.apk
cp "$APK" rep_fw.apk
chmod "$(stat -c '%a' "old/$d")" rep_fw.apk
chown "$(stat -c '%u:%g' "old/$d")" rep_fw.apk
sel=$(getfattr --only-values -n security.selinux "old/$d" 2>/dev/null || true)
if [ -n "$sel" ]; then setfattr -n security.selinux -v "$sel" rep_fw.apk; fi
touch -d "@$SOURCE_DATE_EPOCH" rep_fw.apk
mount --bind rep_fw.apk "staging/$d"

check_v22() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib, errno
EXPECTED = ['overlay/TB371FCFramework.apk']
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
                if e.errno == errno.ENODATA: sel = None
                else: raise
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p,'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == EXPECTED, f'unexpected diffs: {diffs}'
for k in EXPECTED:
    assert old[k][:4] == new[k][:4], f'meta mismatch {k}'
assert len(new) == 700
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
print('V22_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v22 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v22.img staging > v22.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v22rep.img staging > v22rep.log 2>&1
cmp v22.img v22rep.img
"$EROFS/fsck/fsck.erofs" --extract v22.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v22.img new
check_v22 old new
cmp new/overlay/TB371FCFramework.apk "$APK"
umount new
umount staging/overlay/TB371FCFramework.apk
umount staging
umount old
s=$(stat -c %s v22.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v22.img | cut -c1-64)
n=vendor-V22-NOLAUNCHBLUR-$(echo "$h" | cut -c1-8).img
cp v22.img "$OUT/$n"; cmp v22.img "$OUT/$n"
cp "$APK" "$OUT/TB371FCFramework_v22.apk"
echo "$h  $n" > "$OUT/SHA256SUMS"
sha256sum "$OUT/TB371FCFramework_v22.apk" >> "$OUT/SHA256SUMS"
echo "V22_PACKED $n size=$s sha256=$h"
