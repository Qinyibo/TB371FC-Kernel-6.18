#!/usr/bin/env bash
# Arguments: boot v2 image, existing member, replacement file, fresh directory.
set -euo pipefail
test "$#" = 4
base=$(realpath "$1")
target=$2
replacement=$(realpath "$3")
mkdir "$4"
cd "$4"
unpack_bootimg --boot_img "$base" --out orig --format=mkbootimg > args
mkdir before rd verify-rd
(cd before; gzip -dc ../orig/ramdisk | cpio --quiet -idm --no-absolute-filenames)
test -f "before/$target"
test ! -L "before/$target"
cp -a before/. rd/
cat "$replacement" > "rd/$target"
# Restore each member mtime from the original newc archive.
python3 - <<'PY'
import gzip,os,stat
from pathlib import Path
with gzip.open('orig/ramdisk','rb') as stream:
    while True:
        header=stream.read(110)
        assert header[:6]==b'070701'
        fields=[int(header[i:i+8],16) for i in range(6,110,8)]
        mtime,size,namesize=fields[5],fields[6],fields[11]
        name=stream.read(namesize)[:-1].decode()
        if name=='TRAILER!!!':
            break
        assert not name.startswith('/') and '..' not in Path(name).parts
        os.utime(Path('rd')/name,(mtime,mtime),follow_symlinks=False)
        stream.seek((-(110+namesize))%4+size+(-size)%4,1)
PY
(cd rd; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc --reproducible | gzip -n -9 > ../ramdisk)
python3 - <<'PY'
from pathlib import Path
import shlex,subprocess
args=shlex.split(Path("args").read_text())
assert args[args.index('--header_version')+1]=='2'
args[args.index('--ramdisk')+1]='ramdisk'
subprocess.run(['mkbootimg',*args,'-o','boot.img'],check=True)
PY
unpack_bootimg --boot_img boot.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args |cmp - args
cmp verify/kernel orig/kernel
cmp verify/dtb orig/dtb
cmp verify/ramdisk ramdisk
(cd verify-rd;gzip -dc ../verify/ramdisk | cpio --quiet -idm --no-absolute-filenames)
python3 - "$replacement" "$target" <<'PY'
from pathlib import Path
import stat,sys,hashlib
def tree(base):
    result={}
    for p in Path(base).rglob('*'):
        s=p.lstat()
        name=str(p.relative_to(base))
        value=None
        if stat.S_ISREG(s.st_mode):
            value=hashlib.sha256(p.read_bytes()).hexdigest()
        elif stat.S_ISLNK(s.st_mode):
            value=str(p.readlink())
        result[name]=(s.st_mode,s.st_uid,s.st_gid,s.st_rdev,value)
    return result
orig=tree('before')
test=tree('verify-rd')
key=sys.argv[2]
assert orig.keys()==test.keys()
assert [k for k,v in orig.items() if v!=test[k]]==[key]
assert test[key][:-1]==orig[key][:-1]
assert test[key][-1]==hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
print(len(test),'entries: only changed:',key)
PY
test "$(stat -c %s boot.img)" -le 100663296
stat -c '%s bytes' boot.img
sha256sum boot.img
