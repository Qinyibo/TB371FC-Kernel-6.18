#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/var/tmp/role47-01a293b9/ubuntu/usr/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v14/vendor-V14-AUDFIX-HWC03-7517e668.img
BASE_SHA=7517e6688d6f1633c6c361227c327904362759d5191a110d4474052cdae8132d
HWC03=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hwc03/composer.hwc03
HWC04=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hwc04/composer.hwc04
OUT15=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v15
WIFI_SHA=b0cfcf22ddb73d115a1316ae22fd7da1b410ea61d56d9fa5a766cb73f227fdfd

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$HWC04"
mkdir -p "$OUT15"

python3 - "$HWC03" "$HWC04" <<'PY'
import struct, subprocess, sys
def elf_check(p):
    data = open(p, 'rb').read()
    assert data[:4] == b'\x7fELF' and data[4] == 2
    e_phoff = struct.unpack_from('<Q', data, 32)[0]
    e_phentsize, e_phnum = struct.unpack_from('<HH', data, 54)
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', data, off)
        if p_type == 1:
            assert p_align >= 0x4000 and (p_offset % 0x4000) == (p_vaddr % 0x4000), f'{p}: not 16KiB aligned'
    needed = [l for l in subprocess.check_output(['readelf', '-d', p], text=True).splitlines() if '(NEEDED)' in l]
    und = sorted({l.split()[-1] for l in subprocess.check_output(['nm', '-D', '-u', p], text=True).splitlines() if l.strip()})
    return needed, und
n3, u3 = elf_check(sys.argv[1])
n4, u4 = elf_check(sys.argv[2])
assert n3 == n4 and u3 == u4, 'ELF ABI drift!'
print(f'HWC04_ELF_ABI_OK 16KiB=OK NEEDED={len(n4)} UND={len(u4)} identical_to_HWC03')
PY

tmp=$(mktemp -d /var/tmp/v15pack.XXXXXX)
trap 'cd /; umount "$tmp/new15" 2>/dev/null || true; umount "$tmp/staging/bin/hw" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new15 tmp_hw
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp -a old/bin/hw/. tmp_hw/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/bin/hw | tr -d '\000')" tmp_hw
touch -r old/bin/hw tmp_hw
TARGET=tmp_hw/android.hardware.composer.hwc3-service.drm
ORIG=old/bin/hw/android.hardware.composer.hwc3-service.drm
cp "$HWC04" "$TARGET"
chmod --reference="$ORIG" "$TARGET"
chown --reference="$ORIG" "$TARGET"
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux "$ORIG" | tr -d '\000')" "$TARGET"
touch -d "@$SOURCE_DATE_EPOCH" "$TARGET"
mount --bind tmp_hw staging/bin/hw

check_v15() {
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
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['bin/hw/android.hardware.composer.hwc3-service.drm'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 700
assert new['etc/wifi/wpa_supplicant_overlay.conf'][4] == wifi_sha
assert all(b'unlabeled' not in v[3] for v in new.values())
print('V15_TREE_VERIFIED entries=700 unlabeled=0 wifi_overlay=OK diffs=', diffs)
PY
}

check_v15 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v15.img staging > v15.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v15rep.img staging > v15rep.log 2>&1
cmp v15.img v15rep.img
"$EROFS/fsck/fsck.erofs" --extract v15.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v15.img new15
check_v15 old new15
cmp new15/bin/hw/android.hardware.composer.hwc3-service.drm "$HWC04"
! grep -q '<postprocess>' new15/etc/audio_effects_config.xml
umount new15
umount staging/bin/hw
umount staging
umount old

s15=$(stat -c %s v15.img); test "$s15" -le 580661248 && test "$((s15 % 4096))" -eq 0
h15=$(sha256sum v15.img | cut -c1-64)
n15=vendor-V15-AUDFIX-HWC04-$(echo "$h15" | cut -c1-8).img
cp v15.img "$OUT15/$n15"; cmp v15.img "$OUT15/$n15"
echo "$h15  $n15" > "$OUT15/SHA256SUMS"
echo "V15_PACKED $n15 size=$s15 sha256=$h15"
