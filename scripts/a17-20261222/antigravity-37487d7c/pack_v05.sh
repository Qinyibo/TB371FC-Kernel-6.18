#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc/vendor-TU03-HWC02-DC-66f98e9e.img
XML=/mnt/e/TB371FC-Repair-1219/native-stage1/audio/audio_effects_config.xml
OUT5=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec  $BASE" | sha256sum -c -
mkdir -p "$OUT5"
tmp=$(mktemp -d /var/tmp/v05.XXXXXX)
trap 'cd /; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new5" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new5 tmp_etc
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp -a old/etc/. tmp_etc/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc | tr -d '\000')" tmp_etc
touch -r old/etc tmp_etc
cp "$XML" tmp_etc/audio_effects_config.xml
chmod 0644 tmp_etc/audio_effects_config.xml
chown 0:0 tmp_etc/audio_effects_config.xml
setfattr -n security.selinux -v "u:object_r:vendor_configs_file:s0" tmp_etc/audio_effects_config.xml
touch -d "@$SOURCE_DATE_EPOCH" tmp_etc/audio_effects_config.xml
mount --bind tmp_etc staging/etc
mount --bind old/etc/hexagonrpcd-root staging/etc/hexagonrpcd-root

check_v05() {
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
assert set(old) == set(new), (set(old) - set(new), set(new) - set(old))
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['etc/audio_effects_config.xml'], f'unexpected diffs vs V04: {diffs[:10]}'
assert len(new) == 698
assert all(b'unlabeled' not in v[3] for v in new.values())
assert new['etc/audio_effects_config.xml'][3].rstrip(b'\0') == b'u:object_r:vendor_configs_file:s0'
print('V05_TREE_VERIFIED entries=698 unlabeled=0 diffs=', diffs)
PY
}

check_v05 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v05.img staging > v05.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v05rep.img staging > v05rep.log 2>&1
cmp v05.img v05rep.img
"$EROFS/fsck/fsck.erofs" --extract v05.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v05.img new5
check_v05 old new5
cmp new5/etc/audio_effects_config.xml "$XML"
umount new5
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old
s5=$(stat -c %s v05.img); test "$s5" -le 580661248 && test "$((s5 % 4096))" -eq 0
h5=$(sha256sum v05.img | cut -c1-64)
n5=vendor-TU03-HWC02-DC-AUD01-$(echo "$h5" | cut -c1-8).img
cp v05.img "$OUT5/$n5"; cmp v05.img "$OUT5/$n5"
echo "$h5  $n5" > "$OUT5/SHA256SUMS"
echo "V05_PACKED $n5 size=$s5 sha256=$h5"
