#!/bin/sh
set -eu
cd /root
mount --make-rprivate /
export SOURCE_DATE_EPOCH=1796963693
test "$(sha256sum control-mt.img|cut -d' ' -f1)" = a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c
cmp control-mt.img "$V"
cp -a old/etc/fstab.tb371fc fs48-fstab
cat "$R/aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc" >fs48-fstab
python3 - <<'PY'
from pathlib import Path
orig=Path('old/etc/fstab.tb371fc').read_bytes()
wanted=orig.replace(b'latemount,wait,fileencryption=',b'latemount,wait,check,fileencryption=')
assert len(wanted)==len(orig)+6 and Path('fs48-fstab').read_bytes()==wanted
PY
touch -r old/etc/fstab.tb371fc fs48-fstab
mount --bind fs48-fstab old/etc/fstab.tb371fc
for x in fs48-a fs48-b; do
 mkfs.erofs -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$x.img" old >"$x.log" 2>&1
 sha256sum "$x.img"
done
umount old/etc/fstab.tb371fc
cmp fs48-a.img fs48-b.img
test "$(sha256sum fs48-a.img|cut -d' ' -f1)" = ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066
test "$(stat -c %s fs48-a.img)" = 110534656
fsck.erofs --extract fs48-a.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec fs48-a.img new
python3 - <<'PY'
from pathlib import Path
import hashlib,os,stat
def entries(folder):
 r=Path(folder);result={}
 for p in [r,*r.rglob('*')]:
  st=p.lstat()
  x={k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
  assert x['security.selinux'].startswith(b'u:object_r:') and b'unlabeled' not in x['security.selinux']
  h=hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(st.st_mode) else os.readlink(p) if p.is_symlink() else None
  result[str(p.relative_to(r))]=(st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_mtime_ns,x,h)
 return result
a,b=entries('old'),entries('new')
assert set(a)==set(b) and len(a)==696
c=[k for k in a if a[k]!=b[k]]
assert c==['etc/fstab.tb371fc'] and a[c[0]][:-1]==b[c[0]][:-1]
print('PASS',len(a),'entries; unlabeled 0; only change',c)
PY
cp fs48-a.img "$C/vendor-fs48.img"
cmp fs48-a.img "$C/vendor-fs48.img"
echo ARTIFACT_OK
