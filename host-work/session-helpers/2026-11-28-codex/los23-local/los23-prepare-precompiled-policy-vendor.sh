#!/usr/bin/env bash
set -euo pipefail

images=$(realpath "${1:?supply the test-014 RAM images}")
policy=$(realpath "${2:?supply the audited precompiled policy directory}")
out=${3:?supply a new directory on ext4}
mkdir "$out"
cd "$out"
out=$PWD
mkdir system vendor tree readback
cleanup() {
    if mountpoint -q "$out/readback"; then umount "$out/readback"; fi
    if mountpoint -q "$out/vendor"; then umount "$out/vendor"; fi
    if mountpoint -q "$out/system"; then umount "$out/system"; fi
}
trap cleanup EXIT
mount -t ext4 -o loop,ro,noload,nosuid,nodev,noexec "$images/system.raw" system
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$images/vendor.raw" vendor
sha256sum -c "$policy/inputs.sha256"
(cd "$policy"; sha256sum -c precompiled-policy.sha256)
cp -a vendor/. tree/

python3 - "$policy/precompiled_sepolicy" <<'PY'
from pathlib import Path
import os
import shutil
import sys

selinux = Path("tree/etc/selinux")
base = selinux / "precompiled_sepolicy"
context = os.getxattr(selinux / "vendor_sepolicy.cil", "security.selinux")

def add(source, target):
    if target.exists() or target.is_symlink():
        raise SystemExit(f"Unexpected precompiled input: {target}")
    shutil.copyfile(source, target)
    target.chmod(0o644)
    os.setxattr(target, "security.selinux", context)

add(Path(sys.argv[1]), base)
for partition, mount in (("plat", "system/system"), ("system_ext", "system/system/system_ext"), ("product", "system/system/product")):
    name = f"{partition}_sepolicy_and_mapping.sha256"
    digest = Path(mount, "etc/selinux", name)
    if digest.is_file():
        if len(digest.read_text().splitlines()[0]) != 64:
            raise SystemExit(f"Invalid policy ID: {digest}")
        add(digest, base.with_suffix(f".{name}"))
PY
mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000003 -L TB371FC_SOFT vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$out/vendor.raw" readback
for path in tree/etc/selinux/precompiled_sepolicy*; do cmp "$path" "readback/${path#tree/}"; done
cmp -- vendor/etc/selinux/vendor_sepolicy.cil readback/etc/selinux/vendor_sepolicy.cil
gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$images/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
