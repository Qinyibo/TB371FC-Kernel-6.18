#!/bin/sh
set -eu
modprobe erofs
V12=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img
V13=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v13/vendor-V13-AUDFIX-7bcf8f08.img
echo "=== V12 superblock ==="
/root/erofs-utils-1.8.3/dump/dump.erofs "$V12" 2>&1 | head -n 20
echo "=== V13 superblock ==="
/root/erofs-utils-1.8.3/dump/dump.erofs "$V13" 2>&1 | head -n 20
tmp=$(mktemp -d /var/tmp/cmpv1213.XXXXXX)
trap 'umount "$tmp/a" 2>/dev/null || true; umount "$tmp/b" 2>/dev/null || true; rm -rf "$tmp"' EXIT
mkdir "$tmp/a" "$tmp/b"
mount -t erofs -o loop,ro "$V12" "$tmp/a"
mount -t erofs -o loop,ro "$V13" "$tmp/b"
python3 - "$tmp/a" "$tmp/b" <<'PY'
import os, sys, hashlib
def walk(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in (['.'] + dns + fns if dp == root else dns + fns):
            p = os.path.join(dp, name)
            rel = os.path.relpath(p, root)
            st = os.lstat(p)
            xattrs = {k: os.getxattr(p, k, follow_symlinks=False) for k in sorted(os.listxattr(p, follow_symlinks=False))}
            data = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, int(st.st_mtime), xattrs, data)
    return out
a, b = walk(sys.argv[1]), walk(sys.argv[2])
diffs = sorted(k for k in (set(a) | set(b)) if a.get(k) != b.get(k))
print('TOTAL_DIFFS:', len(diffs))
for k in diffs:
    print('DIFF', k)
    print('  V12:', a.get(k))
    print('  V13:', b.get(k))
PY
diff -u "$tmp/a/etc/audio_effects_config.xml" "$tmp/b/etc/audio_effects_config.xml" || true
