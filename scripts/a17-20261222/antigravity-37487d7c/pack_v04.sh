#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img
XML=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/display_id_0.xml
OUT4=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29  $BASE" | sha256sum -c -
mkdir -p "$OUT4"
tmp=$(mktemp -d /var/tmp/v04.XXXXXX)
trap 'cd /; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new4" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new4 tmp_etc
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp -a old/etc/. tmp_etc/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc | tr -d '\000')" tmp_etc
touch -r old/etc tmp_etc
mkdir -m 0755 tmp_etc/displayconfig
cp "$XML" tmp_etc/displayconfig/display_id_0.xml
chmod 0644 tmp_etc/displayconfig/display_id_0.xml
chown 0:0 tmp_etc/displayconfig tmp_etc/displayconfig/display_id_0.xml
setfattr -n security.selinux -v "u:object_r:vendor_configs_file:s0" tmp_etc/displayconfig
setfattr -n security.selinux -v "u:object_r:vendor_configs_file:s0" tmp_etc/displayconfig/display_id_0.xml
touch -d "@$SOURCE_DATE_EPOCH" tmp_etc/displayconfig tmp_etc/displayconfig/display_id_0.xml
mount --bind tmp_etc staging/etc
mount --bind old/etc/hexagonrpcd-root staging/etc/hexagonrpcd-root

check_v04() {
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
            sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            if os.path.islink(p):
                data = os.readlink(p)
            elif os.path.isfile(p):
                data = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            else:
                data = None
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) - set(new) == set()
added = sorted(set(new) - set(old))
assert added == ['etc/displayconfig', 'etc/displayconfig/display_id_0.xml'], added
diffs = [k for k in old if old[k] != new[k]]
assert diffs == [], f'unexpected diffs vs V03: {diffs[:10]}'
assert len(new) == 698
assert all(b'unlabeled' not in v[3] for v in new.values())
for a in added:
    assert new[a][3].rstrip(b'\0') == b'u:object_r:vendor_configs_file:s0', (a, new[a])
print('V04_TREE_VERIFIED entries=698 unlabeled=0 diffs=0 added=', added)
PY
}

check_v04 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v04.img staging > v04.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v04rep.img staging > v04rep.log 2>&1
cmp v04.img v04rep.img
"$EROFS/fsck/fsck.erofs" --extract v04.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v04.img new4
check_v04 old new4
cmp new4/etc/displayconfig/display_id_0.xml "$XML"
umount new4
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old
s4=$(stat -c %s v04.img); test "$s4" -le 580661248 && test "$((s4 % 4096))" -eq 0
h4=$(sha256sum v04.img | cut -c1-64)
n4=vendor-TU03-HWC02-DC-$(echo "$h4" | cut -c1-8).img
cp v04.img "$OUT4/$n4"; cmp v04.img "$OUT4/$n4"
echo "$h4  $n4" > "$OUT4/SHA256SUMS"
echo "V04_PACKED $n4 size=$s4 sha256=$h4"
