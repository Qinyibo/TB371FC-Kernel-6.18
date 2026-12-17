#!/usr/bin/env bash
set -euo pipefail

baseline=$(realpath "${1:?supply the baseline vendor.raw}")
candidate=$(realpath "${2:?supply the candidate vendor.raw}")
verification=${3:-keymint-libs}
case $verification in
    keymint-libs|precompiled-policy) ;;
    *) printf 'Unknown vendor change: %s\n' "$verification" >&2; exit 2 ;;
esac
mounts=$(mktemp -d)
mkdir "$mounts/baseline" "$mounts/candidate"
cleanup() {
    if mountpoint -q "$mounts/candidate"; then umount "$mounts/candidate"; fi
    if mountpoint -q "$mounts/baseline"; then umount "$mounts/baseline"; fi
    rmdir "$mounts/baseline" "$mounts/candidate" "$mounts"
}
trap cleanup EXIT
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$baseline" "$mounts/baseline"
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$candidate" "$mounts/candidate"

python3 - "$mounts" "$verification" <<'PY'
import filecmp
import os
from pathlib import Path
import stat
import sys

root = Path(sys.argv[1])
if sys.argv[2] == "precompiled-policy":
    expected = {
        "etc/selinux/precompiled_sepolicy",
        "etc/selinux/precompiled_sepolicy.plat_sepolicy_and_mapping.sha256",
        "etc/selinux/precompiled_sepolicy.product_sepolicy_and_mapping.sha256",
        "etc/selinux/precompiled_sepolicy.system_ext_sepolicy_and_mapping.sha256",
    }
    reference_file = "etc/selinux/vendor_sepolicy.cil"
else:
    expected = {
        "lib64/tb371fc-soft-security/libc++.so",
        "lib64/tb371fc-soft-security/libcrypto.so",
    }
    reference_file = "lib64/tb371fc-soft-security/libkeymint.so"


def walk(root):
    return {path.relative_to(root).as_posix(): path for path in root.rglob("*")}


def metadata(path):
    attrs = {name: os.getxattr(path, name, follow_symlinks=False)
             for name in os.listxattr(path, follow_symlinks=False)}
    info = path.lstat()
    return info.st_mode, info.st_uid, info.st_gid, info.st_rdev, attrs


before, after = walk(root / "baseline"), walk(root / "candidate")
if before.keys() - after.keys() or after.keys() - before.keys() != expected:
    raise SystemExit("Unexpected paths in candidate vendor")
for name, original in before.items():
    current = after[name]
    if metadata(original) != metadata(current):
        raise SystemExit(f"Metadata changed for {name}")
    if original.is_symlink() and os.readlink(original) != os.readlink(current):
        raise SystemExit(f"Link target changed for {name}")
    if stat.S_ISREG(original.lstat().st_mode) and not filecmp.cmp(original, current, shallow=False):
        raise SystemExit(f"File bytes changed for {name}")
for name in sorted(expected):
    if metadata(after[name]) != metadata(after[reference_file]):
        raise SystemExit(f"Unexpected metadata for {name}")
    print(f"Added {name}")
print(f"Verified {len(before)} existing paths, including regular file bytes, symlinks, permissions and xattrs")
PY
