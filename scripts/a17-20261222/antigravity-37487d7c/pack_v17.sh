#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v16/vendor-V16-AUDFIX-HWC04-JDSP-35af78e1.img
BASE_SHA=35af78e136191ecb9ede1d367a07cc6d53b4516238a6fb1e6ea763aae2e02e35
SO1=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v17-csd/libv4l2_codec2_components.so
SO2=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v17-csd/libv4l2_codec2_v4l2.so
XML16B=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/audio_effects_config_v16b.xml
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v17

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -s "$SO1" && test -s "$SO2" && test -s "$XML16B"
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v17pack.XXXXXX)
trap 'cd /; umount "$tmp/staging/etc/audio_effects_config.xml" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_components.so" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_v4l2.so" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

python3 - "$SO1" "$SO2" old/lib64/libv4l2_codec2_components.so old/lib64/libv4l2_codec2_v4l2.so <<'PY'
import re, subprocess, sys
def elf_info(p):
    ph = subprocess.check_output(['readelf', '-lW', p], text=True)
    loads = [int(m.group(1), 16) for m in re.finditer(r'^\s*LOAD\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+0x([0-9a-f]+)', ph, re.M)]
    assert loads and all(a >= 0x4000 for a in loads), f'16KiB align fail {p}: {loads}'
    dyn = subprocess.check_output(['readelf', '-d', p], text=True)
    needed = re.findall(r'Shared library: \[([^\]]+)\]', dyn)
    nm = subprocess.check_output(['nm', '-D', '--undefined-only', p], text=True)
    und = {l.split()[-1] for l in nm.splitlines() if l.strip()}
    return needed, und
for new_p, old_p in [(sys.argv[1], sys.argv[3]), (sys.argv[2], sys.argv[4])]:
    nn, un = elf_info(new_p)
    no, uo = elf_info(old_p)
    assert nn == no, f'NEEDED changed {new_p}: {nn} != {no}'
    added = sorted(un - uo)
    print(f'ELF_OK {new_p.split("/")[-1]} 16KiB=OK NEEDED={len(nn)} UND={len(un)} added={added}')
PY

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

cp "$XML16B" xml16b.xml
chmod --reference=old/etc/audio_effects_config.xml xml16b.xml
chown --reference=old/etc/audio_effects_config.xml xml16b.xml
setfattr -n security.selinux -v "$(getfattr --only-values -n security.selinux old/etc/audio_effects_config.xml | tr -d '\000')" xml16b.xml
touch -d "@$SOURCE_DATE_EPOCH" xml16b.xml
mount --bind xml16b.xml staging/etc/audio_effects_config.xml

check_v17() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib, errno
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
                if e.errno == errno.ENODATA:
                    sel = None
                else:
                    raise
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
assert diffs == ['etc/audio_effects_config.xml', 'lib64/libv4l2_codec2_components.so', 'lib64/libv4l2_codec2_v4l2.so'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 700, f'entries={len(new)}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
for d in diffs:
    want = b'u:object_r:vendor_configs_file:s0' if d.endswith('.xml') else b'u:object_r:vendor_file:s0'
    assert new[d][3] is not None and new[d][3].rstrip(b'\0') == want
print('V17_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v17 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v17.img staging > v17.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v17rep.img staging > v17rep.log 2>&1
cmp v17.img v17rep.img
"$EROFS/fsck/fsck.erofs" --extract v17.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v17.img new
check_v17 old new
cmp new/etc/audio_effects_config.xml "$XML16B"
cmp new/lib64/libv4l2_codec2_components.so "$SO1"
cmp new/lib64/libv4l2_codec2_v4l2.so "$SO2"
umount new
umount staging/etc/audio_effects_config.xml
umount staging/lib64/libv4l2_codec2_v4l2.so
umount staging/lib64/libv4l2_codec2_components.so
umount staging
umount old
s=$(stat -c %s v17.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v17.img | cut -c1-64)
n=vendor-V17-AUDFIX-HWC04-JDSP-CSD-$(echo "$h" | cut -c1-8).img
cp v17.img "$OUT/$n"; cmp v17.img "$OUT/$n"
echo "$h  $n" > "$OUT/SHA256SUMS"
echo "V17_PACKED $n size=$s sha256=$h"
