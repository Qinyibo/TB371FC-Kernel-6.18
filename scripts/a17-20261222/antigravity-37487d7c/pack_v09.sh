#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
BASE=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
BASE_SHA=c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2
NEW_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay/TB371FCFramework.apk
NEW_APK_SHA=265cdcd991f79abffca07902d91937cdf1b6ea5bdbfa0005856bd3ef3ff9d591
OUT_DIR=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
echo "$NEW_APK_SHA  $NEW_APK" | sha256sum -c -
mkdir -p "$OUT_DIR"

# Read exact UUID and compression hint from V08 superblock
VUUID=$(python3 - "$BASE" <<'PY'
import sys, uuid, struct
with open(sys.argv[1], 'rb') as f:
    f.seek(1024)
    sb = f.read(128)
magic, = struct.unpack_from('<I', sb, 0)
assert magic == 0xE0F5E1E2, hex(magic)
print(uuid.UUID(bytes=sb[48:64]))
PY
)
echo "V08_UUID=$VUUID"

# Check if dump.erofs tells compression algorithm
"$EROFS/dump/dump.erofs" "$BASE" | head -n 20 || true

tmp=$(mktemp -d /var/tmp/v09pack.XXXXXX)
trap 'cd /; umount "$tmp/new" 2>/dev/null || true; umount "$tmp/staging/overlay/TB371FCFramework.apk" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp "$NEW_APK" new_apk
chmod --reference=old/overlay/TB371FCFramework.apk new_apk
chown --reference=old/overlay/TB371FCFramework.apk new_apk
SEL=$(getfattr --only-values -n security.selinux old/overlay/TB371FCFramework.apk | tr -d '\000')
echo "ORIG_SEL=$SEL"
setfattr -n security.selinux -v "$SEL" new_apk
touch -d "@$SOURCE_DATE_EPOCH" new_apk
mount --bind new_apk staging/overlay/TB371FCFramework.apk

check_vendor() {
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
            try:
                sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61:
                    sel = None
                else:
                    raise
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new), (len(old), len(new))
diffs = sorted(k for k in old if old[k] != new[k])
want = ['overlay/TB371FCFramework.apk']
assert diffs == want, f'unexpected diffs: {diffs[:10]}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
assert new[want[0]][3] == old[want[0]][3] and new[want[0]][3] is not None
assert new[want[0]][:3] == old[want[0]][:3]
print(f'V09_TREE_VERIFIED entries={len(new)} unlabeled=0 sel={new[want[0]][3]} diffs={diffs}')
PY
}

check_vendor old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v1.img staging > v1.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v2.img staging > v2.log 2>&1
cmp v1.img v2.img
"$EROFS/fsck/fsck.erofs" --extract v1.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v1.img new
check_vendor old new
cmp new/overlay/TB371FCFramework.apk "$NEW_APK"
umount new
umount staging/overlay/TB371FCFramework.apk
umount staging
umount old

sz=$(stat -c %s v1.img)
test "$((sz % 4096))" -eq 0
test "$sz" -le 580661248
hs=$(sha256sum v1.img | cut -c1-64)
nm=vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144-$(echo "$hs" | cut -c1-8).img
cp v1.img "$OUT_DIR/$nm"; cmp v1.img "$OUT_DIR/$nm"
echo "$hs  $nm" > "$OUT_DIR/SHA256SUMS"
echo "V09_PACKED $nm size=$sz sha256=$hs"
