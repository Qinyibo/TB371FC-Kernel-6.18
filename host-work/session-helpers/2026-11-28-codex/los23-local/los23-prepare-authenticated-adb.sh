#!/usr/bin/env bash
set -euo pipefail
project=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
transport=${1:?supply the previous transport directory}
public_key=${2:?supply the authorized Windows ADB public key file}
out=${3:?supply a new output directory}
mkdir "$out"
cd "$out"
cp --reflink=auto --sparse=always "$transport/system.raw" system.raw
for name in vendor.raw vendor.gz data.raw data.gz; do
    ln "$transport/$name" "$name"
done
debugfs -R 'dump /system/build.prop orig-build.prop' system.raw
debugfs -R 'stat /adb_keys' system.raw | grep -F 'Fast link dest: "/product/etc/security/adb_keys"' >/dev/null
python3 - "$public_key" <<'PY'
import base64
from pathlib import Path
import re
import sys
path = Path(sys.argv[1])
key = path.read_text().split()
if len(key) < 1 or len(base64.b64decode(key[0], validate=True)) != 524:
    raise ValueError("Expected an Android ADB public key")
Path("authorized-key").write_text(f"{key[0]} tb371fc-host\n")
props = Path("orig-build.prop").read_text()
props, count = re.subn(r"(?m)^ro\.adb\.secure=0$", "ro.adb.secure=1", props)
if count != 1:
    raise ValueError(f"Expected exactly one insecure ADB default, found {count}")
Path("new-build.prop").write_text(props)
PY
cp -- "$project/los23-tb371fc-adb.rc" adb.rc
cat > adb.debugfs <<'DEBUGFS'
rm /system/build.prop
write new-build.prop /system/build.prop
ea_set /system/build.prop security.selinux u:object_r:system_file:s0
rm /adb_keys
write authorized-key /adb_keys
ea_set /adb_keys security.selinux u:object_r:system_file:s0
write adb.rc /system/etc/init/init.tb371fc-test-adb.rc
ea_set /system/etc/init/init.tb371fc-test-adb.rc security.selinux u:object_r:system_file:s0
DEBUGFS
debugfs -w -f adb.debugfs system.raw > debugfs.log 2>&1
debugfs -R 'dump /system/build.prop read-build.prop' system.raw
debugfs -R 'dump /adb_keys read-key' system.raw
debugfs -R 'dump /system/etc/init/init.tb371fc-test-adb.rc read-adb.rc' system.raw
cmp new-build.prop read-build.prop
cmp authorized-key read-key
cmp adb.rc read-adb.rc
gzip -n -1 -c system.raw > system.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256 transport.sha256 transport.sizes
