#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/usr/sbin:/var/tmp/role47-01a293b9/ubuntu/usr/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
WORK_ROOT=/var/tmp/role47-01a293b9/ubuntu/work
AVB="$WORK_ROOT/external/avb/avbtool.py"
KEY_DIR="$WORK_ROOT/hardware/interfaces/apexkey"
SIGNAPK="$WORK_ROOT/out/host/linux-x86/framework/signapk.jar"
SCRATCH=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
LIVE_APEX="$SCRATCH/live_audio_apex/com.android.hardware.audio.apex"
JDSP_SO=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v08-jdsp/libjamesdspaidl.so
XML8="$SCRATCH/audio_effects_config_v08.xml"
BASE_DIR=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb
OUT8=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01

read -r BASE_SHA BASE_NAME < "$BASE_DIR/SHA256SUMS"
BASE="$BASE_DIR/$BASE_NAME"

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -f "$JDSP_SO"
test -f "$LIVE_APEX"
test -f "$SIGNAPK"
mkdir -p "$OUT8"

tmp=$(mktemp -d /var/tmp/v08pack.XXXXXX)
trap 'cd /; umount "$tmp/apex_new" 2>/dev/null || true; umount "$tmp/apex_stage/lib64/soundfx" 2>/dev/null || true; umount "$tmp/apex_stage" 2>/dev/null || true; umount "$tmp/apex_old" 2>/dev/null || true; umount "$tmp/staging/etc/hexagonrpcd-root" 2>/dev/null || true; umount "$tmp/staging/etc" 2>/dev/null || true; umount "$tmp/staging/apex" 2>/dev/null || true; umount "$tmp/staging/build.prop" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new8" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"

# --- Step 1: Verify ELF NEEDED + 16 KiB alignment of libjamesdspaidl.so ---
echo "=== ELF CHECK libjamesdspaidl.so ==="
readelf -h -l -d "$JDSP_SO" | grep -E 'Machine:|LOAD|NEEDED|SONAME' | head -n 40
python3 - "$JDSP_SO" <<'PY'
import struct, sys
data = open(sys.argv[1], 'rb').read()
assert data[:4] == b'\x7fELF' and data[4] == 2, 'not ELF64'
e_phoff = struct.unpack_from('<Q', data, 32)[0]
e_phentsize, e_phnum = struct.unpack_from('<HH', data, 54)
for i in range(e_phnum):
    off = e_phoff + i * e_phentsize
    p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', data, off)
    if p_type == 1: # PT_LOAD
        assert p_align >= 0x4000 and (p_offset % 0x4000) == (p_vaddr % 0x4000), f'not 16KiB aligned: align={hex(p_align)} off={hex(p_offset)} vaddr={hex(p_vaddr)}'
print('JDSP_16K_ALIGN_OK')
PY

# --- Step 2: Repack exact live com.android.hardware.audio.apex adding ONLY lib64/soundfx/libjamesdspaidl.so ---
mkdir apex_zip apex_old apex_stage apex_soundfx apex_new
python3 - "$LIVE_APEX" apex_zip <<'PY'
import sys, zipfile, os
with zipfile.ZipFile(sys.argv[1], 'r') as z:
    z.extractall(sys.argv[2])
    print('ORIG_APEX_MEMBERS:', [i.filename for i in z.infolist()])
PY

# Strip AVB footer copy into raw payload image? Better: use avbtool erase_footer? No, copy original fs size (54046720 B) directly.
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

# Copy soundfx directory and add ONLY libjamesdspaidl.so with identical ownership/mode/context
cp -a apex_old/lib64/soundfx/. apex_soundfx/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux apex_old/lib64/soundfx | tr -d '\000')" apex_soundfx 2>/dev/null || true
cp "$JDSP_SO" apex_soundfx/libjamesdspaidl.so
chmod 0644 apex_soundfx/libjamesdspaidl.so
chown 1000:1000 apex_soundfx/libjamesdspaidl.so
# Copy selinux xattr from sibling libspatializersw.so if present
SIB_SEL=$(getfattr --only-values -n security.selinux apex_old/lib64/soundfx/libspatializersw.so 2>/dev/null | tr -d '\000' || true)
if [ -n "$SIB_SEL" ]; then
    setfattr -n security.selinux -v "$SIB_SEL" apex_soundfx/libjamesdspaidl.so
else
    setfattr -n security.selinux -v "u:object_r:vendor_file:s0" apex_soundfx/libjamesdspaidl.so 2>/dev/null || true
fi
touch -d "@0" apex_soundfx/libjamesdspaidl.so
touch -r apex_old/lib64/soundfx apex_soundfx
mount --bind apex_soundfx apex_stage/lib64/soundfx

# Build deterministic EROFS apex payload matching live UUID & features (sb_csum mtime xattr_filter 0padding)
"$EROFS/mkfs/mkfs.erofs" -T 0 -U 7d1522e1-9dfa-5edb-a43e-98e3a4d20250 -zlz4hc,9 apex_payload_raw.img apex_stage > apex_erofs.log 2>&1
"$EROFS/fsck/fsck.erofs" --extract apex_payload_raw.img >/dev/null

# Verify APEX tree diff == ['lib64/soundfx/libjamesdspaidl.so']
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
added = sorted(set(b) - set(a))
removed = sorted(set(a) - set(b))
changed = sorted(k for k in (set(a) & set(b)) if a[k] != b[k])
assert added == ['lib64/soundfx/libjamesdspaidl.so'], f'added={added}'
assert not removed, f'removed={removed}'
assert not changed, f'changed={changed}'
print('APEX_FS_DIFF_VERIFIED added=', added)
PY
umount apex_new
umount apex_stage/lib64/soundfx
umount apex_stage
umount apex_old

# Run avbtool (needs openssl) and signapk.jar (needs java + libconscrypt_openjdk_jni.so) inside Ubuntu chroot
cp apex_payload_raw.img apex_payload_signed.img
mkdir -p "$tmp/ub_work"
cp apex_payload_signed.img "$tmp/ub_work/apex_payload_signed.img"
mkdir -p /var/tmp/role47-01a293b9/ubuntu/tmp/v08sign_37487d7c
mount --bind "$tmp/ub_work" /var/tmp/role47-01a293b9/ubuntu/tmp/v08sign_37487d7c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -eu -c '
    python3 /work/external/avb/avbtool.py add_hashtree_footer \
        --image /tmp/v08sign_37487d7c/apex_payload_signed.img \
        --partition_name "" \
        --do_not_generate_fec \
        --hash_algorithm sha256 \
        --salt 8691b93c9d0a528bbd75acc5d98a6c294b0d3753064878dcc89cffa1a6e37f65 \
        --algorithm SHA256_RSA4096 \
        --key /work/hardware/interfaces/apexkey/com.android.hardware.pem \
        --prop apex.key:com.android.hardware \
        --rollback_index 0
    python3 /work/external/avb/avbtool.py info_image --image /tmp/v08sign_37487d7c/apex_payload_signed.img
'
cp "$tmp/ub_work/apex_payload_signed.img" apex_payload_signed.img

# Rebuild APEX zip preserving exact member compression types and timestamps, then sign with signapk.jar
cp apex_payload_signed.img apex_zip/apex_payload.img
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
        data = open(p, 'rb').read()
        nz.writestr(zi, data)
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
        /tmp/v08sign_37487d7c/unsigned.apex /tmp/v08sign_37487d7c/com.android.hardware.audio.apex
'
cp "$tmp/ub_work/com.android.hardware.audio.apex" com.android.hardware.audio.apex
umount /var/tmp/role47-01a293b9/ubuntu/tmp/v08sign_37487d7c
rmdir /var/tmp/role47-01a293b9/ubuntu/tmp/v08sign_37487d7c 2>/dev/null || true
python3 - com.android.hardware.audio.apex <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1], 'r') as z:
    info = z.getinfo('apex_payload.img')
    assert info.compress_type == 0, 'apex_payload.img must be stored'
    print('SIGNED_APEX_OK payload_size=', info.file_size, 'hdr_off=', info.header_offset)
PY

# --- Step 3: Pack vendor_a V08 over V07 (only apex, audio_effects_config.xml, build.prop cleanup) ---
mkdir old staging new8 tmp_etc tmp_apex
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

cp -a old/etc/. tmp_etc/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc | tr -d '\000')" tmp_etc
touch -r old/etc tmp_etc
cp "$XML8" tmp_etc/audio_effects_config.xml
chmod 0644 tmp_etc/audio_effects_config.xml
chown 0:0 tmp_etc/audio_effects_config.xml
setfattr -n security.selinux -v "u:object_r:vendor_configs_file:s0" tmp_etc/audio_effects_config.xml
touch -d "@$SOURCE_DATE_EPOCH" tmp_etc/audio_effects_config.xml
mount --bind tmp_etc staging/etc
mount --bind old/etc/hexagonrpcd-root staging/etc/hexagonrpcd-root

cp -a old/apex/. tmp_apex/
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/apex | tr -d '\000')" tmp_apex
touch -r old/apex tmp_apex
cp com.android.hardware.audio.apex tmp_apex/com.android.hardware.audio.apex
chmod 0644 tmp_apex/com.android.hardware.audio.apex
chown 0:0 tmp_apex/com.android.hardware.audio.apex
APEX_SEL=$(getfattr --only-values -n security.selinux old/apex/com.android.hardware.audio.apex | tr -d '\000')
setfattr -n security.selinux -v "$APEX_SEL" tmp_apex/com.android.hardware.audio.apex
touch -d "@$SOURCE_DATE_EPOCH" tmp_apex/com.android.hardware.audio.apex
mount --bind tmp_apex staging/apex

# Remove ro.audio.spatializer_enabled=true (AOSP SpatializerSw is a broken stub, never advertise fake capability)
python3 - old/build.prop new_build.prop <<'PY'
import sys
txt = open(sys.argv[1], 'r', encoding='utf8').read()
target = 'ro.audio.spatializer_enabled=true\n'
assert txt.count(target) == 1
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(txt.replace(target, '', 1))
PY
chown 0:0 new_build.prop
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/build.prop | tr -d '\000')" new_build.prop
chmod --reference=old/build.prop new_build.prop
touch -d "@$SOURCE_DATE_EPOCH" new_build.prop
mount --bind new_build.prop staging/build.prop

check_v08() {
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
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, data)
    return out
old = walk_meta(sys.argv[1]); new = walk_meta(sys.argv[2])
assert set(old) == set(new)
diffs = sorted(k for k in old if old[k] != new[k])
assert diffs == ['apex/com.android.hardware.audio.apex', 'build.prop', 'etc/audio_effects_config.xml'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 698
assert all(b'unlabeled' not in v[3] for v in new.values())
print('V08_TREE_VERIFIED entries=698 unlabeled=0 diffs=', diffs)
PY
}

check_v08 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v08.img staging > v08.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v08rep.img staging > v08rep.log 2>&1
cmp v08.img v08rep.img
"$EROFS/fsck/fsck.erofs" --extract v08.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v08.img new8
check_v08 old new8
cmp new8/etc/audio_effects_config.xml "$XML8"
! grep -q 'ro.audio.spatializer_enabled' new8/build.prop
umount new8
umount staging/build.prop
umount staging/apex
umount staging/etc/hexagonrpcd-root
umount staging/etc
umount staging
umount old

s8=$(stat -c %s v08.img); test "$s8" -le 580661248 && test "$((s8 % 4096))" -eq 0
h8=$(sha256sum v08.img | cut -c1-64)
n8=vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-$(echo "$h8" | cut -c1-8).img
cp v08.img "$OUT8/$n8"; cmp v08.img "$OUT8/$n8"
echo "$h8  $n8" > "$OUT8/SHA256SUMS"
cp com.android.hardware.audio.apex "$OUT8/com.android.hardware.audio.apex"
sha256sum com.android.hardware.audio.apex > "$OUT8/APEX.SHA256SUMS"
echo "V08_PACKED $n8 size=$s8 sha256=$h8"
