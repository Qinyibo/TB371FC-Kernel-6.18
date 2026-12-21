#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/bin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
EROFS=/root/erofs-utils-1.8.3
BASE=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v17/vendor-V17-AUDFIX-HWC04-JDSP-CSD-e1128c67.img
BASE_SHA=e1128c673c9b20660645eb751cbf93ef28ea3b524eeb429629e107d4da0b454b
SO1=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v18-csd/libv4l2_codec2_components.so
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v18

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
test -s "$SO1"
mkdir -p "$OUT"
tmp=$(mktemp -d /var/tmp/v18pack.XXXXXX)
trap 'cd /; umount "$tmp/staging/lib64/libv4l2_codec2_components.so" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; umount "$tmp/new" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

python3 - "$SO1" old/lib64/libv4l2_codec2_components.so <<'PY'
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
nn, un = elf_info(sys.argv[1])
no, uo = elf_info(sys.argv[2])
assert nn == no and un == uo, f'ELF drift: {nn==no} {sorted(un-uo)}'
print(f'ELF_OK libv4l2_codec2_components.so 16KiB=OK NEEDED={len(nn)} UND={len(un)}')
PY

cp "$SO1" c1.so
chmod 0644 c1.so
chown 0:0 c1.so
setfattr -n security.selinux -v "u:object_r:vendor_file:s0" c1.so
touch -d "@$SOURCE_DATE_EPOCH" c1.so
mount --bind c1.so staging/lib64/libv4l2_codec2_components.so

check_v18() {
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
assert diffs == ['lib64/libv4l2_codec2_components.so'], f'unexpected diffs: {diffs[:10]}'
assert len(new) == 700, f'entries={len(new)}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in new.values())
assert new['lib64/libv4l2_codec2_components.so'][3].rstrip(b'\0') == b'u:object_r:vendor_file:s0'
print('V18_TREE_VERIFIED entries=700 unlabeled=0 diffs=', diffs)
PY
}

check_v18 old staging
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v18.img staging > v18.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 v18rep.img staging > v18rep.log 2>&1
cmp v18.img v18rep.img
"$EROFS/fsck/fsck.erofs" --extract v18.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec v18.img new
check_v18 old new
cmp new/lib64/libv4l2_codec2_components.so "$SO1"
umount new
umount staging/lib64/libv4l2_codec2_components.so
umount staging
umount old
s=$(stat -c %s v18.img); test "$s" -le 580661248 && test "$((s % 4096))" -eq 0
h=$(sha256sum v18.img | cut -c1-64)
n=vendor-V18-AUDFIX-HWC04-JDSP-CSD2-$(echo "$h" | cut -c1-8).img
cp v18.img "$OUT/$n"; cmp v18.img "$OUT/$n"
echo "$h  $n" > "$OUT/SHA256SUMS"
echo "V18_PACKED $n size=$s sha256=$h"
