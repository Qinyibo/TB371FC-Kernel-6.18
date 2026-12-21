#!/bin/sh
set -eu
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
V08=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
V09=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144-094791a5.img
EROFS=/root/erofs-utils-1.8.3

echo "=== 1. DUMP.EROFS V08 vs V09 ==="
"$EROFS/dump/dump.erofs" "$V08" > /tmp/d08.txt
"$EROFS/dump/dump.erofs" "$V09" > /tmp/d09.txt
diff -u /tmp/d08.txt /tmp/d09.txt || true

echo "=== 2. CHECK V08 vs V09 PACK SCRIPT DIFFERENCES ==="
ls -la <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/pack_*.sh
echo "--- pack_v08 or verify_and_pack_v06.sh ---"
cat <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/verify_and_pack_v06.sh 2>/dev/null || true

echo "=== 3. CHECK V08 vs V09 ROOT/OVERLAY XATTRS & APK SIGNING ==="
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/cmp89.XXXXXX)
trap 'cd /; umount "$TMP/8" 2>/dev/null || true; umount "$TMP/9" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/8" "$TMP/9"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V08" "$TMP/8"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V09" "$TMP/9"
ls -laZ "$TMP/8/overlay/TB371FCFramework.apk" "$TMP/9/overlay/TB371FCFramework.apk"
getfattr -d -m . "$TMP/8/overlay/TB371FCFramework.apk" "$TMP/9/overlay/TB371FCFramework.apk" || true
ls -laZ "$TMP/8/etc/selinux" "$TMP/9/etc/selinux" | head -n 10
python3 - "$TMP/8/overlay/TB371FCFramework.apk" "$TMP/9/overlay/TB371FCFramework.apk" <<'PY'
import sys, zipfile
for p in sys.argv[1:]:
    with zipfile.ZipFile(p) as z:
        print(p, [(i.filename, i.file_size, i.compress_type, i.header_offset) for i in z.infolist()])
PY
echo "=== 4. CHECK V09 FSCK ==="
"$EROFS/fsck/fsck.erofs" "$V09" && echo "V09_FSCK_OK"
"$EROFS/dump/dump.erofs" -s "$V08" | head -n 30
echo "---"
"$EROFS/dump/dump.erofs" -s "$V09" | head -n 30
echo "=== 5. CHECK IF V08 HAS ANY OTHER FILE DIFFS / TIMESTAMPS / XATTRS ==="
python3 - "$TMP/8" "$TMP/9" <<'PY'
import os, sys, hashlib
def walk_all(r):
    out = {}
    for dp, dns, fns in os.walk(r):
        dns.sort(); fns.sort()
        for n in (['.']+dns+fns if dp==r else dns+fns):
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, r)
            st = os.lstat(p)
            xattrs = {}
            for k in os.listxattr(p, follow_symlinks=False):
                xattrs[k] = os.getxattr(p, k, follow_symlinks=False)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, int(st.st_mtime), xattrs, st.st_size if os.path.isfile(p) else None)
    return out
a, b = walk_all(sys.argv[1]), walk_all(sys.argv[2])
diffs = [k for k in sorted(set(a)|set(b)) if a.get(k) != b.get(k)]
print("DIFF_COUNT:", len(diffs))
for k in diffs[:20]:
    print(" ", k, "\n   8:", a.get(k), "\n   9:", b.get(k))
PY
