#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img
SO1=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06b/libv4l2_codec2_components.so
SO2=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06b/libv4l2_codec2_v4l2.so
OUT6=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10pb

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "9a745932e10045f8502bd69c27b4cb1e12229d28dcb5ef2f52c37472375a2209  $BASE" | sha256sum -c -
test -s "$SO1" && test -s "$SO2"
mkdir -p "$OUT6"
tmp=$(mktemp -d /var/tmp/v06bpack.XXXXXX)
trap 'cd /; umount "$tmp/staging/lib64/libv4l2_codec2_components.so" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_v4l2.so" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new6" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new6
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

for pair in "c1.so:$SO1:libv4l2_codec2_components.so" "c2.so:$SO2:libv4l2_codec2_v4l2.so"; do
    local_name="${pair%%:*}"
    rest="${pair#*:}"
    src="${rest%%:*}"
    dst="${rest#*:}"
    cp "$src" "$local_name"
    chmod 0644 "$local_name"
    chown 0:0 "$local_name"
    setfattr -n security.selinux -v "u:object_r:vendor_file:s0" "$local_name"
    touch -d "@$SOURCE_DATE_EPOCH" "$local_name"
    mount --bind "$local_name" "staging/lib64/$dst"
done

check_v06b() {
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
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['lib64/libv4l2_codec2_components.so', 'lib64/libv4l2_codec2_v4l2.so'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 698
assert all(b'unlabeled' not in v[3] for v in new.values())
for d in diffs:
    assert new[d][3].rstrip(b'\0') == b'u:object_r:vendor_file:s0'
print('V06B_TREE_VERIFIED entries=698 unlabeled=0 diffs=', diffs)
PY
}

check_v06b old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v06b.img staging > v06b.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v06brep.img staging > v06brep.log 2>&1
cmp v06b.img v06brep.img
"$EROFS/fsck/fsck.erofs" --extract v06b.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v06b.img new6
check_v06b old new6
cmp new6/lib64/libv4l2_codec2_components.so "$SO1"
cmp new6/lib64/libv4l2_codec2_v4l2.so "$SO2"
umount new6
umount staging/lib64/libv4l2_codec2_v4l2.so
umount staging/lib64/libv4l2_codec2_components.so
umount staging
umount old
s6=$(stat -c %s v06b.img); test "$s6" -le 580661248 && test "$((s6 % 4096))" -eq 0
h6=$(sha256sum v06b.img | cut -c1-64)
n6=vendor-TU03-HWC02-DC-AUD01-HDR10PB-$(echo "$h6" | cut -c1-8).img
cp v06b.img "$OUT6/$n6"; cmp v06b.img "$OUT6/$n6"
echo "$h6  $n6" > "$OUT6/SHA256SUMS"
echo "V06B_PACKED $n6 size=$s6 sha256=$h6"
