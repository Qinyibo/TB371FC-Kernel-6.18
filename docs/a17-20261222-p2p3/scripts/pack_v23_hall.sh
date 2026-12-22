#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=<PROJECT_ROOT>/live-1221-01a2965a-w08/v22-nolaunchblur/vendor-V22-NOLAUNCHBLUR-3176091d.img
BASE_SHA=3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1
BIN=<PROJECT_ROOT>/live-1221-01a2965a-w08/v23-hall/android.hardware.sensors-service.multihal
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/v23-hall

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$BIN"
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v23pack.XXXXXX)
trap 'cd /; umount "$tmp/staging/bin/hw/android.hardware.sensors-service.multihal" 2>/dev/null || true; umount "$tmp/staging/etc/selinux/vendor_sepolicy.cil" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

# 1. Stage patched multihal binary preserving mode/uid/gid/selinux
d1=bin/hw/android.hardware.sensors-service.multihal
cp "$BIN" rep_multihal
chmod "$(stat -c '%a' "old/$d1")" rep_multihal
chown "$(stat -c '%u:%g' "old/$d1")" rep_multihal
sel1=$(getfattr --only-values -n security.selinux "old/$d1" 2>/dev/null || true)
if [ -n "$sel1" ]; then setfattr -n security.selinux -v "$sel1" rep_multihal; fi
touch -d "@$SOURCE_DATE_EPOCH" rep_multihal
mount --bind rep_multihal "staging/$d1"

# 2. Stage vendor_sepolicy.cil adding exact 1-line allow for hal_sensors_default -> uhid_device
d2=etc/selinux/vendor_sepolicy.cil
python3 - "old/$d2" rep_sepolicy.cil <<'PY'
import sys
src = open(sys.argv[1], 'r').read()
anchor = '(allow hal_fingerprint_default uhid_device_202704 (chr_file (ioctl write open)))\n'
add = '(allow hal_sensors_default uhid_device_202704 (chr_file (ioctl write open)))\n'
assert src.count(anchor) == 1, 'anchor missing in vendor_sepolicy.cil'
assert add not in src, 'rule already present'
open(sys.argv[2], 'w').write(src.replace(anchor, anchor + add, 1))
print('SEPOLICY_RULE_ADDED=1')
PY
chmod "$(stat -c '%a' "old/$d2")" rep_sepolicy.cil
chown "$(stat -c '%u:%g' "old/$d2")" rep_sepolicy.cil
sel2=$(getfattr --only-values -n security.selinux "old/$d2" 2>/dev/null || true)
if [ -n "$sel2" ]; then setfattr -n security.selinux -v "$sel2" rep_sepolicy.cil; fi
touch -d "@$SOURCE_DATE_EPOCH" rep_sepolicy.cil
mount --bind rep_sepolicy.cil "staging/$d2"

check_v23() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib, errno
EXPECTED = ['bin/hw/android.hardware.sensors-service.multihal', 'etc/selinux/vendor_sepolicy.cil']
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
print('V23_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v23 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v23.img staging > v23.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v23rep.img staging > v23rep.log 2>&1
cmp v23.img v23rep.img
"$EROFS/fsck/fsck.erofs" --extract v23.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v23.img new
check_v23 old new
cmp "new/$d1" "$BIN"
umount new
umount "staging/$d1"
umount "staging/$d2"
umount staging
umount old
s=$(stat -c %s v23.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v23.img | cut -c1-64)
n=vendor-V23-HALL-$(echo "$h" | cut -c1-8).img
cp v23.img "$OUT/$n"; cmp v23.img "$OUT/$n"
sha256sum "$OUT/$n" "$BIN" > "$OUT/SHA256SUMS"
echo "V23_PACKED $n size=$s sha256=$h"
