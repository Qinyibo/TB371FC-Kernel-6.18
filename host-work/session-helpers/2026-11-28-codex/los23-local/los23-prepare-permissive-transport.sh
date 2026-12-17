#!/usr/bin/env bash
set -euo pipefail

security=$(realpath "${1:?supply the local software-security transport}")
authenticated=$(realpath "${2:?supply the authenticated USB ADB transport}")
out=${3:?supply a new output directory on ext4}
mkdir "$out"
cd "$out"
out=$PWD
mkdir source tree readback
cleanup() {
    if mountpoint -q "$out/readback"; then umount "$out/readback"; fi
    if mountpoint -q "$out/source"; then umount "$out/source"; fi
}
trap cleanup EXIT
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$security/vendor.raw" source
cp -a source/. tree/

python3 - <<'PY'
from pathlib import Path
import os

tree = Path("tree")
policy = tree / "etc/selinux/vendor_sepolicy.cil"
service = "android.hardware.security.keymint-service"
keymint_context = "u:object_r:hal_keymaster_default_exec:s0"
apex_context = "u:object_r:vendor_apex_file:s0"
if "(type hal_keymaster_default_exec)" not in policy.read_text():
    raise SystemExit("The input policy is missing the legacy Keymaster executable domain")

def set_context(relative, context):
    path = tree / relative
    if not path.exists():
        raise SystemExit(f"Missing expected vendor path: {path}")
    os.setxattr(path, "security.selinux", context.encode() + b"\0")

set_context("bin/hw/" + service, keymint_context)
set_context("apex", apex_context)
set_context("apex/com.android.hardware.gatekeeper.nonsecure.apex", apex_context)

contexts = tree / "etc/selinux/vendor_file_contexts"
lines = contexts.read_text()
keymint_path = r"/vendor/bin/hw/android\.hardware\.security\.keymint-service"
if any(line.split()[:1] == [keymint_path] for line in lines.splitlines()):
    raise SystemExit("Unexpected duplicate KeyMint vendor_file_contexts entry")
contexts.write_text(lines.rstrip("\n") + f"\n{keymint_path}  {keymint_context}\n")

services = tree / "etc/selinux/vendor_service_contexts"
name = "android.hardware.security.sharedsecret.ISharedSecret/gatekeeper"
lines = services.read_text() if services.exists() else ""
if any(line.split()[:1] == [name] for line in lines.splitlines()):
    raise SystemExit("Unexpected duplicate Gatekeeper SharedSecret service context")
services.write_text(lines.rstrip("\n") + f"\n{name}  u:object_r:hal_sharedsecret_service:s0\n")
if "security.selinux" not in os.listxattr(services):
    os.setxattr(services, "security.selinux", os.getxattr(contexts, "security.selinux"))
PY

mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000002 -L TB371FC_SOFT vendor.raw tree
fsck.erofs vendor.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$out/vendor.raw" readback
python3 - <<'PY'
from pathlib import Path
import os

paths = (
    "bin/hw/android.hardware.security.keymint-service",
    "apex",
    "apex/com.android.hardware.gatekeeper.nonsecure.apex",
    "etc/selinux/vendor_sepolicy.cil",
    "etc/selinux/vendor_file_contexts",
    "etc/selinux/vendor_service_contexts",
)
for path in paths:
    packed, source = Path("readback", path), Path("tree", path)
    assert os.getxattr(packed, "security.selinux") == os.getxattr(source, "security.selinux"), path
    if source.is_file():
        assert packed.read_bytes() == source.read_bytes(), path
    print(path, os.getxattr(packed, "security.selinux").rstrip(b"\0").decode())
PY
cmp -- source/etc/selinux/vendor_sepolicy.cil readback/etc/selinux/vendor_sepolicy.cil
gzip -n -1 -c vendor.raw > vendor.gz
for name in system.raw system.gz data.raw data.gz; do ln -- "$authenticated/$name" "$name"; done
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
