#!/usr/bin/env bash
set -euo pipefail

baseline=$(realpath "${1:?supply the test-064 Android transport directory}")
sdk=$(realpath "${2:?supply the audited API 36 ARM64 SDK vendor ext4}")
composer=$(realpath "${3:?supply the test-071 vendor install directory}")
out=${4:?supply a new ext4 output directory}
readelf=${READELF:-llvm-readelf-21}

(cd "$baseline"; sha256sum -c images.sha256)
printf '%s  %s\n' 9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e "$sdk" | sha256sum -c -
service=android.hardware.composer.hwc3-service.drm
printf '%s  %s\n' 19b34bd86496c626136ab7e1dec20fac18d7a269f81bccfffe79761c34ac817e "$composer/bin/hw/$service" | sha256sum -c -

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
debugfs -R 'cat /system/etc/llndk.libraries.txt' "$baseline/system.raw" > llndk.libraries.txt
grep -Fxq libbinder_ndk.so llndk.libraries.txt

python3 - "$sdk" "$composer" "$service" "$readelf" <<'PY'
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sdk, source, service, readelf = sys.argv[1:]
before = Path("before")
tree = Path("tree")
source = Path(source)
old = "vendor.qti.hardware.display.composer-service"
bin_dir = Path("bin/hw")
init_dir = Path("etc/init")
manifest_dir = Path("etc/vintf/manifest")
contexts = Path("etc/selinux/vendor_file_contexts")
private = Path("lib64/tb371fc-graphics")
llndk = set(Path("llndk.libraries.txt").read_text().splitlines())


def label(path: Path, template: Path) -> None:
    os.setxattr(tree / path, "security.selinux", os.getxattr(before / template, "security.selinux"))


binary = bin_dir / service
shutil.copyfile(source / binary, tree / binary)
(tree / binary).chmod(0o755)
os.chown(tree / binary, 0, 2000)
label(binary, bin_dir / old)

for directory, extension in ((init_dir, "rc"), (manifest_dir, "xml")):
    (tree / directory / f"{old}.{extension}").unlink()

fragment = manifest_dir / "hwc3-drm.xml"
shutil.copyfile(source / fragment, tree / fragment)
manifest = ET.parse(tree / fragment)
hal = manifest.find("./hal[@format='aidl']")
if hal is None or (hal.findtext("name"), hal.findtext("version"),
                   hal.findtext("interface/name"), hal.findtext("interface/instance")) != (
    "android.hardware.graphics.composer3", "4", "IComposer", "default"
):
    raise ValueError("Expected frozen Composer v4 default VINTF instance")
label(fragment, manifest_dir / f"{old}.xml")

rc = init_dir / "hwc3-drm.rc"
(tree / rc).write_text(
    f"service vendor.hwcomposer-3 /vendor/{binary}\n"
    "    class hal animation\n"
    "    interface aidl android.hardware.graphics.composer3.IComposer/default\n"
    "    user system\n"
    "    group graphics drmrpc\n"
    "    capabilities SYS_NICE\n"
    "    disabled\n"
    "    oneshot\n"
    f"    setenv LD_LIBRARY_PATH /vendor/{private}\n",
    encoding="ascii",
)
label(rc, init_dir / f"{old}.rc")

context_pattern = re.escape(service)
with (tree / contexts).open("a", encoding="ascii") as listing:
    listing.write(
        f"\n/(vendor|system/vendor)/bin/hw/{context_pattern} "
        "u:object_r:hal_graphics_composer_default_exec:s0\n"
    )

(tree / private).mkdir()
label(private, Path("lib64"))
todo = [binary]
copied = set()
while todo:
    current = todo.pop()
    dynamic = subprocess.check_output([readelf, "-d", tree / current], text=True)
    needed = set(re.findall(r"\(NEEDED\).*Shared library: \[([A-Za-z0-9_.@+-]+)\]", dynamic))
    for name in sorted(needed - llndk - copied):
        library = private / name
        subprocess.run(["debugfs", "-R", f"dump /lib64/{name} {tree / library}", sdk], check=True)
        if not (tree / library).is_file() or not (tree / library).stat().st_size:
            raise ValueError(f"Missing SDK 36 graphics dependency: {name}")
        (tree / library).chmod(0o644)
        label(library, Path("lib64/libdrm.so"))
        copied.add(name)
        todo.append(library)

with Path("graphics.sha256").open("w", encoding="ascii") as listing:
    for path in (binary, rc, fragment, contexts, *(private / name for name in sorted(copied))):
        print(hashlib.sha256((tree / path).read_bytes()).hexdigest(), f" {path}", file=listing)
print(f"Staged {len(copied)} private SDK 36 dependencies")
PY

mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000072 -L TB371FC_GRAPHICS vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$out/vendor.raw" after
(cd after; sha256sum -c ../graphics.sha256)
test ! -e "after/etc/init/vendor.qti.hardware.display.composer-service.rc"
test ! -e "after/etc/vintf/manifest/vendor.qti.hardware.display.composer-service.xml"
python3 - <<'PY'
import filecmp
import os
from pathlib import Path
import stat

before, after, tree = map(Path, ("before", "after", "tree"))
expected = {Path(line.split(maxsplit=1)[1].strip())
            for line in Path("graphics.sha256").read_text().splitlines()}
private = Path("lib64/tb371fc-graphics")
removed = {
    Path("etc/init/vendor.qti.hardware.display.composer-service.rc"),
    Path("etc/vintf/manifest/vendor.qti.hardware.display.composer-service.xml"),
}
original = {path.relative_to(before) for path in before.rglob("*")}
new = {path.relative_to(after) for path in after.rglob("*")}
if original - new != removed or new - original != (expected | {private}) - original:
    raise ValueError("Unexpected vendor path changes")


def metadata(path):
    info = path.lstat()
    xattrs = {key: os.getxattr(path, key, follow_symlinks=False)
              for key in os.listxattr(path, follow_symlinks=False)}
    return info.st_mode, info.st_uid, info.st_gid, info.st_rdev, xattrs


for item in sorted(new | {Path(".")}):
    actual = after / item
    source = (tree if item in expected or item == private else before) / item
    if metadata(source) != metadata(actual):
        raise ValueError(f"Vendor permissions or labels differ: {item}")
    if source.is_symlink() and os.readlink(source) != os.readlink(actual):
        raise ValueError(f"Vendor symlink differs: {item}")
    if stat.S_ISREG(source.lstat().st_mode) and not filecmp.cmp(source, actual, shallow=False):
        raise ValueError(f"Vendor file bytes differ: {item}")
print(f"Verified bytes, links, permissions and xattrs for {len(new)} vendor entries")
PY

gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$baseline/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
