#!/usr/bin/env bash
set -euo pipefail

input=$(realpath "${1:?supply the baseline RAM transport directory}")
output=${2:?supply a new output directory on WSL ext4}
mode=${3:-wifi}
helper=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cache=/apex/decompressed/com.android.wifi@360499999.decompressed.apex
umask 022
(cd "$input"; sha256sum -c images.sha256)
mkdir -- "$output"
cd "$output"

if [ "$mode" = all ]; then
    python3 "$helper/los23-extract-system-capex.py" "$input/system.raw" > capex-cache.sha256
elif [ "$mode" = wifi ]; then
    debugfs -R 'dump /system/apex/com.android.wifi.capex wifi.capex' "$input/system.raw"
    python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile

with ZipFile("wifi.capex") as capex:
    inner = capex.getinfo("original_apex")
    if not 0 < inner.file_size <= 32 * 1024 * 1024:
        raise ValueError("Unexpected size of the signed Wi-Fi APEX")
    Path("wifi.apex").write_bytes(capex.read(inner))
    with ZipFile("wifi.apex") as apex:
        if capex.read("apex_pubkey") != apex.read("apex_pubkey"):
            raise ValueError("CAPEX and signed Wi-Fi APEX public keys differ")
        apex.getinfo("apex_payload.img")
PY
    sha256sum wifi.capex wifi.apex > wifi-apex.sha256
else
    printf 'Unknown CAPEX cache mode: %s\n' "$mode" >&2
    exit 2
fi

cp --reflink=auto --sparse=always "$input/data.raw" data.raw
printf '%s\0' 'u:object_r:apex_data_file:s0' > dir-label
printf '%s\0' 'u:object_r:staging_data_file:s0' > cache-label
cat > seed.debugfs <<EOF
mkdir /apex
mkdir /apex/decompressed
set_inode_field /apex gid 1000
set_inode_field /apex/decompressed gid 1000
ea_set -f dir-label /apex security.selinux
ea_set -f dir-label /apex/decompressed security.selinux
EOF
if [ "$mode" = all ]; then
    while IFS= read -r name; do
        printf 'write %s /apex/decompressed/%s\nea_set -f cache-label /apex/decompressed/%s security.selinux\n' \
            "$name" "$name" "$name" >> seed.debugfs
    done < cache-files
else
    printf 'write wifi.apex %s\nea_set -f cache-label %s security.selinux\n' "$cache" "$cache" >> seed.debugfs
fi
debugfs -w -f seed.debugfs data.raw > debugfs.log 2>&1
verify_cache() {
    debugfs -R "dump $2 readback.apex" data.raw
    debugfs -R "ea_get -f label.readback $2 security.selinux" data.raw
    cmp "$1" readback.apex
    cmp cache-label label.readback
    rm -- readback.apex label.readback
}
if [ "$mode" = all ]; then
    while IFS= read -r name; do verify_cache "$name" "/apex/decompressed/$name"; done < cache-files
else
    verify_cache wifi.apex "$cache"
fi
test "$(stat -c %s data.raw)" = "$(stat -c %s "$input/data.raw")"
e2fsck -fn data.raw

for name in system.raw system.gz vendor.raw vendor.gz; do
    ln -- "$input/$name" "$name"
done
gzip -n -1 -c data.raw > data.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
if [ "$mode" = all ]; then
    cat capex-cache.sha256
else
    cat wifi-apex.sha256
fi
cat images.sha256
