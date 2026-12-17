#!/usr/bin/env bash
set -euo pipefail

test "$#" -eq 3
baseline=$(realpath "$1")
delivery=$(realpath "$2")
out=$3
allocator=android.hardware.graphics.allocator-service.minigbm
mapper=mapper.minigbm.so

printf '%s  %s\n' \
    c2c8500f6eae0211ae504116325a6c34207351709f4bc983b39366625ac84735 "$baseline/vendor.raw" \
    3d65b04445bd0e8b44faa587a7e44ba888d15571b4ca8ce9a7cc46182a273bd1 "$delivery/build/$allocator" \
    78da3b0dd102a6853c30a579e63857c03e2755a2cd23fd7be6d671f0f9a4b565 "$delivery/build/$mapper" | sha256sum -c -
(cd "$baseline"; sha256sum -c images.sha256)

mkdir -- "$out"
cd -- "$out"
out=$PWD
mkdir before tree after
cleanup() {
    for name in after before; do
        if mountpoint -q "$out/$name"; then umount "$out/$name"; fi
    done
}
trap cleanup EXIT
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$baseline/vendor.raw" before
cp -a before/. tree/

install -m 0755 "$delivery/build/$allocator" "tree/bin/hw/$allocator"
install -m 0644 "$delivery/build/$mapper" "tree/lib64/hw/$mapper"
cat > tree/etc/init/allocator.minigbm.rc <<'RC'
service vendor.graphics.allocator /vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
    class hal animation
    interface aidl android.hardware.graphics.allocator.IAllocator/default
    user system
    group graphics drmrpc
    capabilities SYS_NICE
    setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-graphics
    disabled
    oneshot
    task_profiles ServiceCapacityLow
RC

cat > tree/etc/vintf/manifest/allocator-minigbm.xml <<'XML'
<manifest version="1.0" type="device">
    <hal format="aidl">
        <name>android.hardware.graphics.allocator</name>
        <version>2</version>
        <fqname>IAllocator/default</fqname>
    </hal>
</manifest>
XML
cat > tree/etc/vintf/manifest/mapper-minigbm.xml <<'XML'
<manifest version="1.0" type="device">
    <hal format="native">
        <name>mapper</name>
        <version>5.0</version>
        <fqname>@5.0/minigbm</fqname>
    </hal>
</manifest>
XML

python3 - "$allocator" "$mapper" <<'PY'
import os
from pathlib import Path
import sys

allocator, mapper = sys.argv[1:]
before, tree = map(Path, ("before", "tree"))
bin_path = Path("bin/hw", allocator)
mapper_path = Path("lib64/hw", mapper)
contexts = Path("etc/selinux/vendor_file_contexts")
templates = {
    Path("etc/init/allocator.minigbm.rc"): Path("etc/init/vendor.qti.hardware.display.allocator-service.rc"),
    Path("etc/vintf/manifest/allocator-minigbm.xml"): Path("etc/vintf/manifest/hwc3-drm.xml"),
    Path("etc/vintf/manifest/mapper-minigbm.xml"): Path("etc/vintf/manifest/hwc3-drm.xml"),
}
labels = {
    bin_path: "u:object_r:hal_graphics_allocator_default_exec:s0",
    mapper_path: "u:object_r:same_process_hal_file:s0",
}

for path in labels.keys() | templates.keys():
    if os.path.lexists(before / path):
        raise ValueError(f"Refusing to replace an existing vendor file: {path}")
for path, template in templates.items():
    attrs = os.getxattr(before / template, "security.selinux")
    os.setxattr(tree / path, "security.selinux", attrs)
for path, label in labels.items():
    os.setxattr(tree / path, "security.selinux", label.encode() + b"\0")
with (tree / contexts).open("a", encoding="utf-8") as rules:
    print("", file=rules)
    print(r"/(vendor|system/vendor)/bin/hw/android\.hardware\.graphics\.allocator-service\.minigbm", labels[bin_path], file=rules)
    print(r"/(vendor|system/vendor)/lib(64)?/hw/mapper\.minigbm\.so", labels[mapper_path], file=rules)
Path("minigbm.paths").write_text("\n".join(map(str, sorted(labels.keys() | templates.keys() | {contexts}))) + "\n")
PY

(cd tree; xargs -d '\n' sha256sum < ../minigbm.paths) > minigbm.sha256
mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000074 -L TB371FC_MINIGBM vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$out/vendor.raw" after
(cd after; sha256sum -c ../minigbm.sha256)
python3 - <<'PY'
import filecmp
import os
from pathlib import Path
import stat

before, tree, after = map(Path, ("before", "tree", "after"))
expected = {Path(line) for line in Path("minigbm.paths").read_text().splitlines()}
old = {path.relative_to(before) for path in before.rglob("*")}
new = {path.relative_to(after) for path in after.rglob("*")}
if old - new or new - old != expected - old:
    raise ValueError("Unexpected vendor paths in the packed image")

def metadata(path):
    info = path.lstat()
    xattrs = {key: os.getxattr(path, key, follow_symlinks=False)
              for key in os.listxattr(path, follow_symlinks=False)}
    return info.st_mode, info.st_uid, info.st_gid, info.st_rdev, xattrs

for entry in sorted(new | {Path(".")}):
    source = (tree if entry in expected else before) / entry
    actual = after / entry
    if metadata(source) != metadata(actual):
        raise ValueError(f"Vendor metadata differs: {entry}")
    if source.is_symlink() and os.readlink(source) != os.readlink(actual):
        raise ValueError(f"Vendor symlink differs: {entry}")
    if stat.S_ISREG(source.lstat().st_mode) and not filecmp.cmp(source, actual, shallow=False):
        raise ValueError(f"Vendor file differs: {entry}")
print(f"Verified bytes, links, permissions and xattrs for {len(new)} vendor entries")
PY

gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$baseline/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
