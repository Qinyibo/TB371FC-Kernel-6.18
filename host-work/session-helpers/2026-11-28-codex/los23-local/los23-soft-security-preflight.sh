#!/usr/bin/env bash
set -euo pipefail
root=/var/tmp/tb371fc-los23-local-20261128
audit=$root/soft-security-audit
mkdir -p "$audit"
stage=$(mktemp -d "$audit/vendor-check.XXXXXXXX")
probe=$stage/xattr
touch "$probe"
python3 - "$probe" <<'PY'
import os
import sys
filename = sys.argv[1]
label = b"u:object_r:vendor_file:s0\0"
os.setxattr(filename, "security.selinux", label)
assert os.getxattr(filename, "security.selinux") == label
print("Windows WSL ext4 supports copying SELinux metadata")
PY
mkdir "$stage/original"
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$root/transport/vendor.raw" "$stage/original"
trap 'umount "$stage/original"' EXIT
python3 - "$stage/original" <<'PY'
from pathlib import Path
import os
import sys
from xml.etree import ElementTree as ET
vendor = Path(sys.argv[1])
for rel in ("etc/selinux/vendor_sepolicy.cil", "etc/vintf/manifest.xml", "etc/init/qseecomd.rc", "etc/init/keymasterd.rc"):
    path = vendor / rel
    print(rel, os.getxattr(path, "security.selinux").rstrip(b"\0").decode() if path.exists() else "absent")
for path in sorted((vendor / "etc/init").glob("*.rc")):
    if any(word in path.name.lower() for word in ("qseecom", "keymaster", "gatekeeper")):
        print(path.relative_to(vendor), [line for line in path.read_text().splitlines() if line.startswith("service ")])
manifest = ET.parse(vendor / "etc/vintf/manifest.xml")
print("Vendor VINTF manifest:", manifest.getroot().attrib)
for entry in manifest.findall("hal"):
    name = entry.findtext("name", "")
    if any(word in name for word in ("keymaster", "keymint", "gatekeeper", "qseecom")):
        print(name, entry.get("format", "hidl"), entry.findtext("version"))
PY
mkfs.erofs --help
