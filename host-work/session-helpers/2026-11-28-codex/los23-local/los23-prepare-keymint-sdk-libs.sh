#!/usr/bin/env bash
set -euo pipefail

images=$(realpath "${1:?supply the test-017 RAM images}")
sdk=$(realpath "${2:?supply the official API 36 ARM64 SDK vendor ext4}")
out=${3:?supply a new ext4 directory}
expected=9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e
printf '%s  %s\n' "$expected" "$sdk" | sha256sum -c -
mkdir "$out"
cd "$out"
out=$PWD
mkdir source tree readback
cleanup() {
    if mountpoint -q "$out/readback"; then umount "$out/readback"; fi
    if mountpoint -q "$out/source"; then umount "$out/source"; fi
}
trap cleanup EXIT
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$images/vendor.raw" source
cp -a source/. tree/

python3 - "$sdk" <<'PY'
from pathlib import Path
import os
import subprocess
import sys

private = Path("tree/lib64/tb371fc-soft-security")
context = os.getxattr(private / "libkeymint.so", "security.selinux")
for name in ("libc++.so", "libcrypto.so"):
    target = private / name
    if target.exists():
        raise SystemExit(f"Existing runtime library: {target}")
    subprocess.run(["debugfs", "-R", f"dump /lib64/{name} {target}", sys.argv[1]], check=True)
    if not target.is_file() or not target.stat().st_size:
        raise SystemExit(f"Missing SDK library: {name}")
    target.chmod(0o644)
    os.setxattr(target, "security.selinux", context)
PY

for name in libc++.so libcrypto.so; do
    llvm-readelf-21 -h -d "tree/lib64/tb371fc-soft-security/$name" | grep -E 'Machine:|NEEDED|SONAME'
done
llvm-nm-21 -D --defined-only tree/lib64/tb371fc-soft-security/libc++.so | grep -F '_ZNSt3__122__libcpp_verbose_abortEPKcz'
llvm-nm-21 -D --defined-only tree/lib64/tb371fc-soft-security/libcrypto.so | grep -F 'ASN1_TIME_set_posix'

mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000004 -L TB371FC_SOFT vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$out/vendor.raw" readback
for name in libc++.so libcrypto.so; do
    cmp "tree/lib64/tb371fc-soft-security/$name" "readback/lib64/tb371fc-soft-security/$name"
done
for path in etc/selinux/vendor_file_contexts etc/selinux/vendor_service_contexts etc/selinux/vendor_sepolicy.cil; do
    cmp "source/$path" "readback/$path"
done
sha256sum readback/lib64/tb371fc-soft-security/{libc++.so,libcrypto.so} > keymint-libs.sha256
gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$images/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat keymint-libs.sha256 images.sha256
