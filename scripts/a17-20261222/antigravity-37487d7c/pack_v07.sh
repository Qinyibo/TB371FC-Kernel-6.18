#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE_DIR=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10pb
read -r BASE_SHA BASE_NAME < "$BASE_DIR/SHA256SUMS"
BASE="$BASE_DIR/$BASE_NAME"
XML=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/audio_effects_config_v07.xml
OUT7=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
mkdir -p "$OUT7"
tmp=$(mktemp -d /var/tmp/v07pack.XXXXXX)
trap 'cd /; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging/build.prop" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new7" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new7 tmp_etc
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

python3 - old/build.prop new_build.prop <<'PY'
import sys
txt = open(sys.argv[1], 'r', encoding='utf8').read()
target = 'ro.audio.monitorRotation=true\n'
assert txt.count(target) == 1
assert 'ro.audio.spatializer_enabled' not in txt
out = txt.replace(target, target + 'ro.audio.spatializer_enabled=true\n', 1)
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(out)
PY
chmod 0600 new_build.prop
chown 0:0 new_build.prop
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/build.prop | tr -d '\000')" new_build.prop
chmod --reference=old/build.prop new_build.prop
touch -d "@$SOURCE_DATE_EPOCH" new_build.prop
mount --bind new_build.prop staging/build.prop

check_v07() {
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
assert diffs == ['build.prop', 'etc/audio_effects_config.xml'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 698
assert all(b'unlabeled' not in v[3] for v in new.values())
print('V07_TREE_VERIFIED entries=698 unlabeled=0 diffs=', diffs)
PY
}

check_v07 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v07.img staging > v07.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v07rep.img staging > v07rep.log 2>&1
cmp v07.img v07rep.img
"$EROFS/fsck/fsck.erofs" --extract v07.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v07.img new7
check_v07 old new7
cmp new7/etc/audio_effects_config.xml "$XML"
grep -q '^ro.audio.spatializer_enabled=true$' new7/build.prop
umount new7
umount staging/build.prop
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old
s7=$(stat -c %s v07.img); test "$s7" -le 580661248 && test "$((s7 % 4096))" -eq 0
h7=$(sha256sum v07.img | cut -c1-64)
n7=vendor-TU03-HWC02-DC-AUD02-HDR10PB-$(echo "$h7" | cut -c1-8).img
cp v07.img "$OUT7/$n7"; cmp v07.img "$OUT7/$n7"
echo "$h7  $n7" > "$OUT7/SHA256SUMS"
echo "V07_PACKED $n7 size=$s7 sha256=$h7"
