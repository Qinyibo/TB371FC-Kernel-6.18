#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/var/tmp/role47-01a293b9/ubuntu/usr/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
WORK_ROOT=/var/tmp/role47-01a293b9/ubuntu/work
AVB="$WORK_ROOT/external/avb/avbtool.py"
SIGNAPK="$WORK_ROOT/out/host/linux-x86/framework/signapk.jar"
SCRATCH=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
JDSP_SO=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/jdsp-v16/libjamesdspaidl.so
XML16="$SCRATCH/audio_effects_config_v16.xml"
BASE_DIR=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v15
OUT16=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v16
WIFI_SHA=b0cfcf22ddb73d115a1316ae22fd7da1b410ea61d56d9fa5a766cb73f227fdfd

read -r BASE_SHA BASE_NAME < "$BASE_DIR/SHA256SUMS"
BASE="$BASE_DIR/$BASE_NAME"

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$JDSP_SO"
test -f "$XML16"
test -f "$SIGNAPK"
mkdir -p "$OUT16"

tmp=$(mktemp -d /var/tmp/v16pack.XXXXXX)
trap 'cd /; umount "$tmp/apex_new" 2>/dev/null || true; umount "$tmp/apex_stage/lib64/soundfx" 2>/dev/null || true; umount "$tmp/apex_stage" 2>/dev/null || true; umount "$tmp/apex_old" 2>/dev/null || true; umount "$tmp/new16" 2>/dev/null || true; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging/apex" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

mkdir old staging new16 tmp_etc tmp_apex apex_zip apex_old apex_stage apex_soundfx apex_new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

# Extract live com.android.hardware.audio.apex from V15
LIVE_APEX="$tmp/old/apex/com.android.hardware.audio.apex"
python3 - "$LIVE_APEX" apex_zip <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1], 'r') as z:
    z.extractall(sys.argv[2])
    print('ORIG_APEX_MEMBERS:', [i.filename for i in z.infolist()])
PY

# Verify ELF ABI & 16 KiB alignment of rebuilt libjamesdspaidl.so vs V15's libjamesdspaidl.so
ORIG_FS_SIZE=$(python3 - "$AVB" apex_zip/apex_payload.img <<'PY'
import subprocess, sys, re
out = subprocess.check_output(['python3', sys.argv[1], 'info_image', '--image', sys.argv[2]], text=True)
m = re.search(r'Original image size:\s+(\d+)\s+bytes', out)
assert m, out
print(m.group(1))
PY
)
dd if=apex_zip/apex_payload.img of=apex_orig_fs.img bs=4096 count="$((ORIG_FS_SIZE / 4096))" status=none
mount -t erofs -o loop,ro,nodev,nosuid,noexec apex_orig_fs.img apex_old
mount -t erofs -o loop,ro,nodev,nosuid,noexec apex_orig_fs.img apex_stage

python3 - apex_old/lib64/soundfx/libjamesdspaidl.so "$JDSP_SO" <<'PY'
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
no, uo = elf_check(sys.argv[1])
nn, un = elf_check(sys.argv[2])
assert no == nn and set(un).issubset(set(uo)), f'ELF ABI drift! old={len(no)}/{len(uo)} new={len(nn)}/{len(un)} new_u={sorted(set(un)-set(uo))}'
print(f'JDSP_V16_ELF_ABI_OK 16KiB=OK NEEDED={len(nn)} UND={len(un)} removed_u={sorted(set(uo)-set(un))}')
PY

cp -a apex_old/lib64/soundfx/. apex_soundfx/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux apex_old/lib64/soundfx | tr -d '\000')" apex_soundfx
ORIG_JDSP=apex_old/lib64/soundfx/libjamesdspaidl.so
cp "$JDSP_SO" apex_soundfx/libjamesdspaidl.so
chmod --reference="$ORIG_JDSP" apex_soundfx/libjamesdspaidl.so
chown --reference="$ORIG_JDSP" apex_soundfx/libjamesdspaidl.so
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux "$ORIG_JDSP" | tr -d '\000')" apex_soundfx/libjamesdspaidl.so
touch -d "@0" apex_soundfx/libjamesdspaidl.so
touch -r apex_old/lib64/soundfx apex_soundfx
mount --bind apex_soundfx apex_stage/lib64/soundfx

"$EROFS/mkfs/mkfs.erofs" -T 0 -U 7d1522e1-9dfa-5edb-a43e-98e3a4d20250 -zlz4hc,9 apex_payload_raw.img apex_stage > apex_erofs.log 2>&1
"$EROFS/fsck/fsck.erofs" --extract apex_payload_raw.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec apex_payload_raw.img apex_new
python3 - apex_old apex_new <<'PY'
import os, sys, hashlib
def walk(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in dns + fns:
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, data)
    return out
a, b = walk(sys.argv[1]), walk(sys.argv[2])
assert set(a) == set(b), f'diff keys: {set(a)^set(b)}'
changed = sorted(k for k in a if a[k] != b[k])
assert changed == ['lib64/soundfx/libjamesdspaidl.so'], f'changed={changed}'
print('APEX_FS_DIFF_VERIFIED changed=', changed)
PY
umount apex_new
umount apex_stage/lib64/soundfx
umount apex_stage
umount apex_old

# Sign AVB hashtree footer and APEX zip inside Ubuntu chroot
cp apex_payload_raw.img apex_payload_signed.img
mkdir -p "$tmp/ub_work"
cp apex_payload_signed.img "$tmp/ub_work/apex_payload_signed.img"
mkdir -p /var/tmp/role47-01a293b9/ubuntu/tmp/v16sign_37487d7c
mount --bind "$tmp/ub_work" /var/tmp/role47-01a293b9/ubuntu/tmp/v16sign_37487d7c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -eu -c '
    python3 /work/external/avb/avbtool.py add_hashtree_footer \
        --image /tmp/v16sign_37487d7c/apex_payload_signed.img \
        --partition_name "" \
        --do_not_generate_fec \
        --hash_algorithm sha256 \
        --salt 8691b93c9d0a528bbd75acc5d98a6c294b0d3753064878dcc89cffa1a6e37f65 \
        --algorithm SHA256_RSA4096 \
        --key /work/hardware/interfaces/apexkey/com.android.hardware.pem \
        --prop apex.key:com.android.hardware \
        --rollback_index 0
    python3 /work/external/avb/avbtool.py info_image --image /tmp/v16sign_37487d7c/apex_payload_signed.img
'
cp "$tmp/ub_work/apex_payload_signed.img" apex_zip/apex_payload.img
python3 - apex_zip unsigned.apex "$LIVE_APEX" <<'PY'
import sys, zipfile, os
zdir, out_apex, orig_apex = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(orig_apex, 'r') as oz:
    infos = oz.infolist()
with zipfile.ZipFile(out_apex, 'w') as nz:
    for info in infos:
        p = os.path.join(zdir, info.filename)
        zi = zipfile.ZipInfo(info.filename, date_time=(2009, 1, 1, 0, 0, 0))
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        nz.writestr(zi, open(p, 'rb').read())
print('UNSIGNED_APEX_BUILT')
PY
cp unsigned.apex "$tmp/ub_work/unsigned.apex"
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -eu -c '
    JAVA=/work/prebuilts/jdk/jdk21/linux-x86/bin/java
    test -x "$JAVA" || JAVA=$(which java)
    LD_LIBRARY_PATH=/work/prebuilts/jdk/jdk21/linux-x86/lib:/work/prebuilts/jdk/jdk21/linux-x86/lib/jli:/work/out/host/linux-x86/lib64 \
    "$JAVA" -Djava.library.path=/work/out/host/linux-x86/lib64 \
        -jar /work/out/host/linux-x86/framework/signapk.jar -a 4096 \
        /work/hardware/interfaces/apexkey/com.android.hardware.x509.pem \
        /work/hardware/interfaces/apexkey/com.android.hardware.pk8 \
        /tmp/v16sign_37487d7c/unsigned.apex /tmp/v16sign_37487d7c/com.android.hardware.audio.apex
'
cp "$tmp/ub_work/com.android.hardware.audio.apex" com.android.hardware.audio.apex
umount /var/tmp/role47-01a293b9/ubuntu/tmp/v16sign_37487d7c
rmdir /var/tmp/role47-01a293b9/ubuntu/tmp/v16sign_37487d7c 2>/dev/null || true

# Stage vendor_a V16 over V15
cp -a old/etc/. tmp_etc/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc | tr -d '\000')" tmp_etc
touch -r old/etc tmp_etc
cp "$XML16" tmp_etc/audio_effects_config.xml
chmod --reference=old/etc/audio_effects_config.xml tmp_etc/audio_effects_config.xml
chown --reference=old/etc/audio_effects_config.xml tmp_etc/audio_effects_config.xml
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc/audio_effects_config.xml | tr -d '\000')" tmp_etc/audio_effects_config.xml
touch -d "@$SOURCE_DATE_EPOCH" tmp_etc/audio_effects_config.xml
mount --bind tmp_etc staging/etc
mount --bind old/etc/hexagonrpcd-root staging/etc/hexagonrpcd-root

cp -a old/apex/. tmp_apex/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/apex | tr -d '\000')" tmp_apex
touch -r old/apex tmp_apex
cp com.android.hardware.audio.apex tmp_apex/com.android.hardware.audio.apex
chmod --reference=old/apex/com.android.hardware.audio.apex tmp_apex/com.android.hardware.audio.apex
chown --reference=old/apex/com.android.hardware.audio.apex tmp_apex/com.android.hardware.audio.apex
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/apex/com.android.hardware.audio.apex | tr -d '\000')" tmp_apex/com.android.hardware.audio.apex
touch -d "@$SOURCE_DATE_EPOCH" tmp_apex/com.android.hardware.audio.apex
mount --bind tmp_apex staging/apex

check_v16() {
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
assert diffs == ['apex/com.android.hardware.audio.apex', 'etc/audio_effects_config.xml'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 700
assert new['etc/wifi/wpa_supplicant_overlay.conf'][4] == wifi_sha
assert all(b'unlabeled' not in v[3] for v in new.values())
print('V16_TREE_VERIFIED entries=700 unlabeled=0 wifi_overlay=OK diffs=', diffs)
PY
}

check_v16 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v16.img staging > v16.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v16rep.img staging > v16rep.log 2>&1
cmp v16.img v16rep.img
"$EROFS/fsck/fsck.erofs" --extract v16.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v16.img new16
check_v16 old new16
cmp new16/etc/audio_effects_config.xml "$XML16"
! grep -q '<postprocess>' new16/etc/audio_effects_config.xml
grep -q '<devicePort type="AUDIO_DEVICE_OUT_SPEAKER" address="CARD_0_DEV_0">' new16/etc/audio_effects_config.xml
umount new16
umount staging/apex
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old

s16=$(stat -c %s v16.img); test "$s16" -le 580661248 && test "$((s16 % 4096))" -eq 0
h16=$(sha256sum v16.img | cut -c1-64)
n16=vendor-V16-AUDFIX-HWC04-JDSP-$(echo "$h16" | cut -c1-8).img
cp v16.img "$OUT16/$n16"; cmp v16.img "$OUT16/$n16"
echo "$h16  $n16" > "$OUT16/SHA256SUMS"
echo "V16_PACKED $n16 size=$s16 sha256=$h16"
