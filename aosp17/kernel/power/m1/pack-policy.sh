#!/usr/bin/env bash
set -euo pipefail
test "$#" = 2
a17=$(realpath "$(dirname "$0")/../../..")
base=$(realpath "$1")
contexts=$a17/device/lenovo/tb371fc/sepolicy/vendor/genfs_contexts
audit=$a17/kernel/audio/m1/audit-labels.py
mkdir "$2"
cd "$2"
echo "bc0f77cae02a6833f24b3a67092a474c339c2d3dc5996024e9240cc747ef91b2  $base" | sha256sum -c -
mkdir -p orig/vendor out/vendor stage/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
cp -a orig/vendor/. stage/vendor/
file=etc/selinux/vendor_sepolicy.cil
echo "faf80ff8638049c25f3db7f1230f0080cfd0c9d8630fc16f3cbde756ab8e0af2  orig/vendor/$file" | sha256sum -c -
python3 - "$contexts" "stage/vendor/$file" <<'PY'
from pathlib import Path
import sys
rules, target = map(Path, sys.argv[1:])
with target.open("a", encoding="ascii") as out:
    for line in rules.read_text().splitlines():
        if line.endswith(" u:object_r:sysfs_batteryinfo:s0"):
            directive, fs, path, label = line.split()
            assert (directive, fs) == ("genfscon", "sysfs")
            out.write(f"(genfscon sysfs {path} (u object_r sysfs_batteryinfo ((s0) (s0))))\n")
PY
echo "29ac8b8b47495551353623507096a3d3eb3021a8edecd9aea42dd9dc91bd9e23  stage/vendor/$file" | sha256sum -c -
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-pwr.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-pwr.img)" -le 580661248
fsck.erofs vendor-pwr.img
mount -t erofs -o loop,ro vendor-pwr.img out/vendor
trap 'umount out/vendor; umount orig/vendor' EXIT
python3 "$audit" out/vendor
cmp "stage/vendor/$file" "out/vendor/$file"
python3 - "$file" <<'PY'
import hashlib,os,stat,sys
from pathlib import Path
def read_tree(p):
    root=Path(p)
    entries={}
    for f in [root,*root.rglob('*')]:
        st=f.lstat()
        attrs={k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)}
        val=None
        if stat.S_ISREG(st.st_mode):
            with f.open("rb") as stream:
                val=hashlib.file_digest(stream,"sha256").hexdigest()
        if f.is_symlink():val=os.readlink(f)
        entries[str(f.relative_to(root))]=(st.st_mode,st.st_uid,st.st_gid,st.st_rdev,attrs,val)
    return entries
old,new=map(read_tree,["orig/vendor","out/vendor"])
assert old.keys()==new.keys()
changes=[x for x in old if old[x]!=new[x]]
print(len(new),'entries, changed',len(changes),changes[:5])
key=sys.argv[1]
assert changes==[key]
assert old[key][:-1]==new[key][:-1]
print(new[key])
PY
stat -c '%s bytes' vendor-pwr.img
echo "41168d4908910ea56c6a3bf740ad55c779188a3e9f4ce556cd18138977427515  vendor-pwr.img" | sha256sum -c -
