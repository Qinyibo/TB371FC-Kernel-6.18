#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
previous=$base/transport
sdk=$base/sdk-vendor-audit/vendor.ext4
run=$base/soft-security-1
mkdir "$run"
cd "$run"
mkdir source tree transport
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$previous/vendor.raw" "$PWD/source"
trap 'umount "$run/source"' EXIT
cp -a source/. tree/
python3 - "$sdk" <<'PY'
from pathlib import Path
import os
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

sdk = Path(sys.argv[1])
tree = Path("tree")
config_label = b"u:object_r:vendor_configs_file:s0\0"
vendor_label = b"u:object_r:vendor_file:s0\0"
keymint_label = b"u:object_r:hal_keymaster_default_exec:s0\0"


def dump(relative, label, output=None, mode=0o644):
    if output is None:
        output = relative
    destination = tree / output
    if destination.exists():
        raise RuntimeError(f"Target already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = f"dump /{relative} {destination}"
    subprocess.run(["debugfs", "-R", command, sdk], check=True, capture_output=True)
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"Missing SDK input: {relative}")
    destination.chmod(mode)
    os.setxattr(destination, "security.selinux", label)
    return destination


old_rc = (
    "android.hardware.gatekeeper@1.0-service-qti.rc",
    "android.hardware.keymaster@4.1-service-qti.rc",
    "keymasterd.rc",
    "qseecomd.rc",
    "vendor.qti.hardware.qseecom@1.0-service.rc",
)
for filename in old_rc:
    path = tree / "etc/init" / filename
    if not path.is_file():
        raise RuntimeError(f"Expected baseline init file {path}")
    path.unlink()

old_hal_names = {
    "android.hardware.gatekeeper",
    "android.hardware.keymaster",
    "vendor.qti.hardware.qseecom",
}
changed = set()
manifest_dir = tree / "etc/vintf"
for path in (manifest_dir / "manifest.xml", *sorted((manifest_dir / "manifest").glob("*.xml"))):
    parsed = ET.parse(path)
    root = parsed.getroot()
    removed = {hal for hal in root.findall("hal") if hal.findtext("name") in old_hal_names}
    for hal in removed:
        changed.add(hal.findtext("name"))
        root.remove(hal)
    if removed:
        ET.indent(parsed, space="    ")
        parsed.write(path, encoding="utf-8", xml_declaration=True)
if changed != old_hal_names:
    raise RuntimeError(f"Unexpected vendor security HAL declarations: {changed}")

service = "android.hardware.security.keymint-service"
dump("bin/hw/" + service, keymint_label, mode=0o755)
rc = dump("etc/init/" + service + ".rc", config_label)
lines = rc.read_text().rstrip() + "\n    setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-soft-security\n"
rc.write_text(lines)

for name in (
    "android.hardware.security.keymint-service.xml",
    "android.hardware.security.secureclock-service.xml",
    "android.hardware.security.sharedsecret-service.xml",
):
    fragment = dump("etc/vintf/manifest/" + name, config_label)
    ET.parse(fragment)

apex = dump("apex/com.android.hardware.gatekeeper.nonsecure.apex", vendor_label)
if "security.selinux" not in os.listxattr(apex.parent):
    os.setxattr(apex.parent, "security.selinux", vendor_label)

libraries = (
    "android.hardware.security.keymint-V4-ndk.so",
    "android.hardware.security.rkp-V3-ndk.so",
    "android.hardware.security.sharedsecret-V1-ndk.so",
    "android.hardware.security.secureclock-V1-ndk.so",
    "libcppbor.so",
    "libcppcose_rkp.so",
    "libsoft_attestation_cert.so",
    "libkeymaster_portable.so",
    "libkeymaster_messages.so",
    "libkeymint.so",
    "libpuresoftkeymasterdevice.so",
    "lib_android_keymaster_keymint_utils.so",
)
for name in libraries:
    dump("lib64/" + name, vendor_label, "lib64/tb371fc-soft-security/" + name)
os.setxattr(tree / "lib64/tb371fc-soft-security", "security.selinux", vendor_label)

for path in sorted((tree / "etc/init").glob("*.rc")):
    for line in path.read_text(errors="replace").splitlines():
        if re.search(r"\b(?:start|restart|enable|wait)\s+(?:vendor\.qseecomd|/dev/qseecom|gatekeeper-1-0|vendor\.keymasterd|vendor\.keymaster-4-1)\b", line):
            print(f"Legacy reference still present: {path}: {line.strip()}")
PY
mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000001 -L TB371FC_SOFT "$PWD/transport/vendor.raw" tree
fsck.erofs transport/vendor.raw
python3 - <<'PY'
from pathlib import Path
import os
from zipfile import ZipFile
ref = Path("tree/apex/com.android.hardware.gatekeeper.nonsecure.apex")
with ZipFile(ref) as apex:
    assert apex.testzip() is None
    assert {"apex_pubkey", "apex_payload.img"} <= set(apex.namelist())
for name in ("etc/selinux/vendor_sepolicy.cil", "etc/selinux/vendor_file_contexts"):
    source, output = Path("source") / name, Path("tree") / name
    assert source.read_bytes() == output.read_bytes(), name
    assert os.getxattr(source, "security.selinux") == os.getxattr(output, "security.selinux"), name
PY
cd transport
for name in system.raw system.gz data.raw data.gz; do ln "$previous/$name" "$name"; done
gzip -n -1 -c vendor.raw > vendor.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256 transport.sha256 transport.sizes
