#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/var/tmp/role47-01a293b9/ubuntu/usr/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
SCRATCH=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
XML13="$SCRATCH/audio_effects_config_v13.xml"
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img
BASE_SHA=aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d
OUT13=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v13
WIFI_SHA=b0cfcf22ddb73d115a1316ae22fd7da1b410ea61d56d9fa5a766cb73f227fdfd

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$XML13"
mkdir -p "$OUT13"

tmp=$(mktemp -d /var/tmp/v13pack.XXXXXX)
trap 'cd /; umount "$tmp/new13" 2>/dev/null || true; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new13 tmp_etc
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp -a old/etc/. tmp_etc/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc | tr -d '\000')" tmp_etc
touch -r old/etc tmp_etc
cp "$XML13" tmp_etc/audio_effects_config.xml
chmod 0644 tmp_etc/audio_effects_config.xml
chown 0:0 tmp_etc/audio_effects_config.xml
setfattr -n security.selinux -v "u:object_r:vendor_configs_file:s0" tmp_etc/audio_effects_config.xml
touch -d "@$SOURCE_DATE_EPOCH" tmp_etc/audio_effects_config.xml
mount --bind tmp_etc staging/etc
mount --bind old/etc/hexagonrpcd-root staging/etc/hexagonrpcd-root

check_v13() {
    python3 - "$1" "$2" "$WIFI_SHA" <<'PY'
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
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2]); wifi_sha = sys.argv[3]
assert set(old) == set(new), f'entry set mismatch: +{set(new)-set(old)} -{set(old)-set(new)}'
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['etc/audio_effects_config.xml'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 700, f'expected 700 entries, got {len(new)}'
assert new['etc/wifi/wpa_supplicant_overlay.conf'][4] == wifi_sha, 'wifi overlay drift!'
assert all(b'unlabeled' not in v[3] for v in new.values()), 'unlabeled found!'
print('V13_TREE_VERIFIED entries=700 unlabeled=0 wifi_overlay=OK diffs=', diffs)
PY
}

check_v13 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v13.img staging > v13.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v13rep.img staging > v13rep.log 2>&1
cmp v13.img v13rep.img
"$EROFS/fsck/fsck.erofs" --extract v13.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v13.img new13
check_v13 old new13
cmp new13/etc/audio_effects_config.xml "$XML13"
! grep -q '<postprocess>' new13/etc/audio_effects_config.xml
grep -q 'libjamesdspaidl.so' new13/etc/audio_effects_config.xml
grep -q 'libdynamicsprocessingaidl.so' new13/etc/audio_effects_config.xml
# Quick XML well-formed check
python3 -c "import xml.etree.ElementTree as ET, sys; ET.parse(sys.argv[1]); print('XML_PARSE_OK')" new13/etc/audio_effects_config.xml
umount new13
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old

s13=$(stat -c %s v13.img); test "$s13" -le 580661248 && test "$((s13 % 4096))" -eq 0
h13=$(sha256sum v13.img | cut -c1-64)
n13=vendor-V13-AUDFIX-$(echo "$h13" | cut -c1-8).img
cp v13.img "$OUT13/$n13"; cmp v13.img "$OUT13/$n13"
echo "$h13  $n13" > "$OUT13/SHA256SUMS"
echo "V13_PACKED $n13 size=$s13 sha256=$h13"
