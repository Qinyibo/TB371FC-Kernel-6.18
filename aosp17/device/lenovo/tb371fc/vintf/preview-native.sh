#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Evaluate only actual Soong outputs against captured system metadata.
# A successful subset check does not authorize a flash.
set -euo pipefail
if [[ $# != 6 ]]; then
    echo "usage: $0 dumpvars product-vendor framework-metadata running.config new-dir check-c208-vintf.sh" >&2
    exit 2
fi
here=$(dirname "$(realpath "$0")")
vars=$(realpath "$1")
vendor=$(realpath "$2")
framework=$(realpath "$3")
config=$(realpath "$4")
work=$(realpath -m "$5")
check=$(realpath "$6")
test -s "$framework/apex/apex-info-list.xml"
test -s "$framework/system/etc/vintf/compatibility_matrix.device.xml"
test ! -d "$framework/system/bin"
test -s "$vendor/etc/vintf/compatibility_matrix.xml"
python3 -B "$here/check-board.py" metadata "$vars" "$vendor"
mkdir "$work"
for part in system system_ext product odm apex; do
    cp -R "$framework/$part" "$work/$part"
done
mkdir -p "$work/vendor/etc"
cp -R "$vendor/etc/vintf" "$work/vendor/etc/"
echo "Using every VINTF file in $vendor. No installed-image verdict."
exec bash "$check" "$work" "$config"
