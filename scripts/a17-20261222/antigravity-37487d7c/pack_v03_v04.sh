#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
HWC01=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/composer.hdr
HWC02=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/hwc02/composer.hwc02
XML=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/display_id_0.xml
OUT3=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02
OUT4=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519  $BASE
881e1a607f4d5876ac57d7b5b7074690e19aa0c45c0a53e100a20144180fd330  $HWC01
35d591917c7fe70bbd51f190096d7863318a2b520d4384bcc6e27ee016f9ce85  $HWC02" | sha256sum -c -

mkdir -p "$OUT3" "$OUT4"
tmp=$(mktemp -d /var/tmp/v03v04.XXXXXX)
trap 'cd /; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging/bin/hw/android.hardware.composer.hwc3-service.drm" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new3" 2>/dev/null || true; umount "$tmp/new4" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new3 new4 tmp_etc
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

pack() {
    "$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$1.img" "$2" > "$1.log" 2>&1
    sha256sum "$1.img"
}

check_tree() {
    python3 - "$1" "$2" "$3" "$4" <<'PY'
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
target = sys.argv[3]; expect_added = [x for x in sys.argv[4].split(',') if x]
assert set(old) - set(new) == set(), f'removed: {set(old) - set(new)}'
added = sorted(set(new) - set(old))
assert added == sorted(expect_added), f'added: {added} != {expect_added}'
assert all(b'unlabeled' not in v[3] for v in new.values()), 'unlabeled found'
diffs = [k for k in old if old[k] != new[k]]
assert diffs == [target], f'unexpected diffs: {diffs[:10]}'
assert old[target][:4] == new[target][:4], f'meta changed on {target}'
for a in added:
    assert new[a][3].rstrip(b'\0') == b'u:object_r:vendor_configs_file:s0', (a, new[a])
print('TREE_VERIFIED', 'entries=' + str(len(new)), 'unlabeled=0', 'diffs=1', 'added=' + str(added))
PY
}

# 1) Empty round-trip exact
pack control staging
cmp control.img base.img
echo "HWC01_ROUNDTRIP_EXACT"

# 2) V03 via mount --bind (preserves all 695 untouched entries bit-for-bit, including symlink modes!)
lib=bin/hw/android.hardware.composer.hwc3-service.drm
cp -a "old/$lib" driver
cat "$HWC02" > driver
touch -r "old/$lib" driver
mount --bind driver "staging/$lib"
check_tree old staging "$lib" ""
pack v03 staging
pack v03rep staging
cmp v03.img v03rep.img
"$EROFS/fsck/fsck.erofs" --extract v03.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v03.img new3
check_tree old new3 "$lib" ""
cmp "new3/$lib" "$HWC02"
umount new3
s3=$(stat -c %s v03.img); test "$s3" -le 580661248 && test "$((s3 % 4096))" -eq 0
h3=$(sha256sum v03.img | cut -c1-64)
n3=vendor-TU03-HWC02-$(echo "$h3" | cut -c1-8).img
cp v03.img "$OUT3/$n3"; cmp v03.img "$OUT3/$n3"
echo "$h3  $n3" > "$OUT3/SHA256SUMS"
echo "V03_PACKED $n3 size=$s3 sha256=$h3"

# 3) V04 via mount --bind on staging/etc (keeps bin/* symlink modes 0120755 bit-for-bit!)
echo "SYMLINKS_IN_ETC=$(find old/etc -type l | wc -l)"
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
check_tree old staging "$lib" "etc/displayconfig,etc/displayconfig/display_id_0.xml"
pack v04 staging
pack v04rep staging
cmp v04.img v04rep.img
"$EROFS/fsck/fsck.erofs" --extract v04.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v04.img new4
check_tree old new4 "$lib" "etc/displayconfig,etc/displayconfig/display_id_0.xml"
cmp "new4/etc/displayconfig/display_id_0.xml" "$XML"
umount new4
umount staging/etc
umount "staging/$lib"
umount staging
umount old
s4=$(stat -c %s v04.img); test "$s4" -le 580661248 && test "$((s4 % 4096))" -eq 0
h4=$(sha256sum v04.img | cut -c1-64)
n4=vendor-TU03-HWC02-DC-$(echo "$h4" | cut -c1-8).img
cp v04.img "$OUT4/$n4"; cmp v04.img "$OUT4/$n4"
echo "$h4  $n4" > "$OUT4/SHA256SUMS"
echo "V04_PACKED $n4 size=$s4 sha256=$h4"
