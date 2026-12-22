#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=<PROJECT_ROOT>/live-1221-01a2965a-w08/v20-mesa2633/vendor-V20-MESA2633-2c4862c8.img
BASE_SHA=2c4862c86f527503937104c2ed0be5bbaadb96b09be1848fb4f7f4647a5b5322
SRC=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/power_v2
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/v21-final

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v21pack.XXXXXX)
trap 'cd /; for f in etc/powerhint.json etc/init/power.tb371fc.rc; do umount "$tmp/staging/$f" 2>/dev/null || true; done; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

for pair in \
  "powerhint.json:etc/powerhint.json" \
  "power.tb371fc.rc:etc/init/power.tb371fc.rc"; do
    s="${pair%%:*}"
    d="${pair#*:}"
    cp "$SRC/$s" "rep_$s"
    chmod "$(stat -c '%a' "old/$d")" "rep_$s"
    chown "$(stat -c '%u:%g' "old/$d")" "rep_$s"
    sel=$(getfattr --only-values -n security.selinux "old/$d" 2>/dev/null || true)
    if [ -n "$sel" ]; then setfattr -n security.selinux -v "$sel" "rep_$s"; fi
    touch -d "@$SOURCE_DATE_EPOCH" "rep_$s"
    mount --bind "rep_$s" "staging/$d"
done

check_v21() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib, errno
EXPECTED = ['etc/init/power.tb371fc.rc', 'etc/powerhint.json']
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
print('V21_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v21 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v21.img staging > v21.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v21rep.img staging > v21rep.log 2>&1
cmp v21.img v21rep.img
"$EROFS/fsck/fsck.erofs" --extract v21.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v21.img new
check_v21 old new
cmp new/etc/powerhint.json "$SRC/powerhint.json"
cmp new/etc/init/power.tb371fc.rc "$SRC/power.tb371fc.rc"
umount new
umount staging/etc/powerhint.json
umount staging/etc/init/power.tb371fc.rc
umount staging
umount old
s=$(stat -c %s v21.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v21.img | cut -c1-64)
n=vendor-V21-MESA2633-ADPF2-$(echo "$h" | cut -c1-8).img
cp v21.img "$OUT/$n"; cmp v21.img "$OUT/$n"
echo "$h  $n" > "$OUT/SHA256SUMS"
echo "V21_PACKED $n size=$s sha256=$h"
