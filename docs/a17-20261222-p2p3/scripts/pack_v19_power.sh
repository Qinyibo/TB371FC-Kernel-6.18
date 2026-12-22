#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=<PROJECT_ROOT>/live-1221-01a2965a-w08/v18/vendor-V18-AUDFIX-HWC04-JDSP-CSD2-8c7bf659.img
BASE_SHA=8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3
SRC=<PROJECT_ROOT>/live-1221-01a2965a-w08/power-v2
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/v19-power

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v19pack.XXXXXX)
trap 'cd /; for f in bin/hw/android.hardware.power-service.tb371fc etc/powerhint.json etc/init/power.tb371fc.rc; do umount "$tmp/staging/$f" 2>/dev/null || true; done; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

for pair in \
  "android.hardware.power-service.tb371fc:bin/hw/android.hardware.power-service.tb371fc" \
  "powerhint.json:etc/powerhint.json" \
  "power.tb371fc.rc:etc/init/power.tb371fc.rc"; do
    s="${pair%%:*}"
    d="${pair#*:}"
    cp "$SRC/$s" "rep_$s"
    mode=$(stat -c '%a' "old/$d")
    uid=$(stat -c '%u' "old/$d")
    gid=$(stat -c '%g' "old/$d")
    sel=$(getfattr --only-values -n security.selinux "old/$d" 2>/dev/null || true)
    chmod "$mode" "rep_$s"
    chown "$uid:$gid" "rep_$s"
    if [ -n "$sel" ]; then
        setfattr -n security.selinux -v "$sel" "rep_$s"
    fi
    touch -d "@$SOURCE_DATE_EPOCH" "rep_$s"
    mount --bind "rep_$s" "staging/$d"
done

check_v19() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib, errno
EXPECTED = sorted([
    'bin/hw/android.hardware.power-service.tb371fc',
    'etc/powerhint.json',
    'etc/init/power.tb371fc.rc',
])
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
            if os.path.islink(p):
                data = os.readlink(p)
            elif os.path.isfile(p):
                data = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            else:
                data = None
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == EXPECTED, f'unexpected diffs: {diffs}'
for k in EXPECTED:
    assert old[k][:4] == new[k][:4], f'meta mismatch on {k}: {old[k][:4]} vs {new[k][:4]}'
assert len(new) == 700, f'entries={len(new)}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
print('V19_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v19 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v19.img staging > v19.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v19rep.img staging > v19rep.log 2>&1
cmp v19.img v19rep.img
"$EROFS/fsck/fsck.erofs" --extract v19.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v19.img new
check_v19 old new
cmp new/bin/hw/android.hardware.power-service.tb371fc "$SRC/android.hardware.power-service.tb371fc"
cmp new/etc/powerhint.json "$SRC/powerhint.json"
cmp new/etc/init/power.tb371fc.rc "$SRC/power.tb371fc.rc"
umount new
for f in bin/hw/android.hardware.power-service.tb371fc etc/powerhint.json etc/init/power.tb371fc.rc; do
    umount "staging/$f"
done
umount staging
umount old
s=$(stat -c %s v19.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v19.img | cut -c1-64)
n=vendor-V19-POWERV2-$(echo "$h" | cut -c1-8).img
cp v19.img "$OUT/$n"; cmp v19.img "$OUT/$n"
echo "$h  $n" > "$OUT/SHA256SUMS"
echo "V19_PACKED $n size=$s sha256=$h"
