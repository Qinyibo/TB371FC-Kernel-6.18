#!/usr/bin/env bash
set -euo pipefail

input=$(realpath "${1:?supply the baseline RAM transport directory}")
output=${2:?supply a new output directory on ext4}
mkdir -- "$output"
cd -- "$output"
output=$PWD
mkdir before tree after
cleanup() {
    for name in after before; do
        if mountpoint -q "$output/$name"; then umount "$output/$name"; fi
    done
}
trap cleanup EXIT
(cd "$input"; sha256sum -c images.sha256)
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$input/vendor.raw" before
cp -a before/. tree/

cat > boot-hal-audit.py <<'PY'
import difflib
import filecmp
import os
from pathlib import Path
import re
import stat
import sys

before = Path("before")
headers = re.compile(rb"(?m)^service[ \t]+vendor\.boot-hal-1-1[ \t]+[^\r\n]+\r?\n")
services = [(path, match) for path in sorted((before / "etc/init").rglob("*.rc"))
            if path.is_file() and not path.is_symlink()
            for match in headers.finditer(path.read_bytes())]
if len(services) != 1:
    raise SystemExit(f"Expected one Boot HAL service, found {len(services)}")
path, header = services[0]
name = path.relative_to(before)
original = path.read_bytes()
tail = original[header.end():]
next_section = re.search(rb"(?m)^(?:service|on|import)[ \t]", tail)
body = tail[:next_section.start()] if next_section else tail
if re.search(rb"(?m)^[ \t]*(?:oneshot|critical|reboot_on_failure|onrestart)(?:[ \t\r\n]|$)", body):
    raise SystemExit("Unexpected existing Boot HAL lifetime policy")
newline = b"\r\n" if header.group().endswith(b"\r\n") else b"\n"
expected = original[:header.end()] + b"    oneshot" + newline + tail
if sys.argv[1] == "edit":
    (Path("tree") / name).write_bytes(expected)
    sys.exit(0)

after = Path("after")
before_paths = {path.relative_to(before) for path in before.rglob("*")}
after_paths = {path.relative_to(after) for path in after.rglob("*")}
if before_paths != after_paths:
    raise SystemExit("Vendor path list changed")

def metadata(path):
    info = path.lstat()
    attrs = {key: os.getxattr(path, key, follow_symlinks=False)
             for key in os.listxattr(path, follow_symlinks=False)}
    return info.st_mode, info.st_uid, info.st_gid, info.st_rdev, attrs

for item in sorted(before_paths | {Path(".")}):
    old, new = before / item, after / item
    if metadata(old) != metadata(new):
        raise SystemExit(f"Vendor metadata changed: {item}")
    if item == name:
        if new.read_bytes() != expected:
            raise SystemExit(f"Unexpected Boot HAL change: {item}")
    elif old.is_symlink():
        if os.readlink(old) != os.readlink(new):
            raise SystemExit(f"Vendor symlink changed: {item}")
    elif stat.S_ISREG(old.lstat().st_mode) and not filecmp.cmp(old, new, shallow=False):
        raise SystemExit(f"Other vendor content changed: {item}")
sys.stdout.writelines(difflib.unified_diff(original.decode().splitlines(keepends=True),
                                         expected.decode().splitlines(keepends=True),
                                         f"a/{name}", f"b/{name}"))
print(f"Verified bytes, links, permissions and xattrs across {len(before_paths)} vendor paths.")
PY
python3 boot-hal-audit.py edit
mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000003 -L TB371FC_SOFT vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$output/vendor.raw" after
python3 boot-hal-audit.py audit | tee vendor-delta.txt

gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$input/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
