#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
audit=$base/adb-audit
mkdir -p "$audit"
cd "$audit"
debugfs -R 'dump /system/apex/com.android.adbd.capex com.android.adbd.capex' "$base/transport/system.raw"
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile
with ZipFile("com.android.adbd.capex") as capex:
    original = capex.read("original_apex")
    Path("com.android.adbd.apex").write_bytes(original)
with ZipFile("com.android.adbd.apex") as apex:
    Path("adbd.apex_payload.img").write_bytes(apex.read("apex_payload.img"))
PY
file adbd.apex_payload.img
if file -b adbd.apex_payload.img | grep -q -i erofs; then
    fsck.erofs --extract=adbd-apex-tree --no-preserve adbd.apex_payload.img
    find adbd-apex-tree -maxdepth 4 -iname '*adbd*' -print
else
    debugfs -R 'ls -p /etc' adbd.apex_payload.img
    debugfs -R 'ls -p /etc/init' adbd.apex_payload.img
fi
