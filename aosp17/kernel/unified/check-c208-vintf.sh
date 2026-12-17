#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run on the extracted Android 17 / C208 metadata, without ADB or elevated privileges.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "usage: $0 metadata_root running.config" >&2
    exit 2
fi
host=$(realpath "${AOSP_HOST_BIN:?set AOSP_HOST_BIN}")
root=$(realpath "$1")
test -s "$2"
test -s "$root/apex/apex-info-list.xml"
test -s "$root/vendor/etc/vintf/manifest.xml"
test -s "$root/system/etc/vintf/compatibility_matrix.device.xml"
args=()
for part in system vendor product system_ext odm apex; do
    test -d "$root/$part"
    args+=(--dirmap "/$part:$root/$part")
done
# check_vintf.cpp builds dirmap before processing --rootdir in this A17 checkout.
exec "$host/checkvintf" --check-compat "${args[@]}" \
    --property apex.all.ready=true --property ro.product.first_api_level=33 \
    --property ro.boot.product.hardware.sku= --property ro.boot.product.vendor.sku= \
    --kernel "6.18.65:$2"
