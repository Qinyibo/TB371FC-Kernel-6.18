#!/usr/bin/env bash
set -euo pipefail
root=/var/tmp/tb371fc-los23-local-20261128/soft-security-1
cd "$root"
sdk=/var/tmp/tb371fc-los23-local-20261128/sdk-vendor-audit/vendor.ext4
for elf in tree/bin/hw/android.hardware.security.keymint-service tree/lib64/tb371fc-soft-security/*.so; do
    printf '\n%s\n' "${elf##*/}"
    llvm-readelf-21 -d "$elf" |
        sed -n 's/.*NEEDED.*\[\([^]]*\)\].*/\1/p' |
        while read -r lib; do
            if [ -f "tree/lib64/tb371fc-soft-security/$lib" ]; then
                continue
            fi
            if [ -e "tree/lib64/$lib" ]; then
                printf 'stock vendor: %s\n' "$lib"
            else
                printf 'outside vendor namespace path: %s\n' "$lib"
            fi
        done
done
printf '\nSDK Gatekeeper APEX metadata\n'
python3 - <<'PY'
from zipfile import ZipFile

with ZipFile('tree/apex/com.android.hardware.gatekeeper.nonsecure.apex') as z:
    print(' / '.join(z.namelist()))
PY
