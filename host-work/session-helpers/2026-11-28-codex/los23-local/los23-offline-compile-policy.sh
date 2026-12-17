#!/usr/bin/env bash
set -euo pipefail

images=$(realpath "${1:?supply the RAM image directory}")
out=${2:?supply a new policy output directory}
compiler=$(realpath "${3:?supply the host secilc executable}")
test -x "$compiler"
mkdir "$out"
cd "$out"
out=$PWD
mkdir system vendor
cleanup() {
    if mountpoint -q "$out/vendor"; then umount "$out/vendor"; fi
    if mountpoint -q "$out/system"; then umount "$out/system"; fi
}
trap cleanup EXIT
mount -t ext4 -o loop,ro,noload,nosuid,nodev,noexec "$images/system.raw" system
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$images/vendor.raw" vendor

sha256sum "$compiler" > secilc.sha256
vendor_policy=vendor/etc/selinux
platform=system/system/etc/selinux
system_ext=system/system/system_ext/etc/selinux
product=system/system/product/etc/selinux
vendor_version=$(cat "$vendor_policy/plat_sepolicy_vers.txt")
inputs=("$platform/plat_sepolicy.cil" "$platform/mapping/$vendor_version.cil")
for input in \
    "$platform/mapping/$vendor_version.compat.cil" \
    "$system_ext/system_ext_sepolicy.cil" "$system_ext/mapping/$vendor_version.cil" \
    "$system_ext/mapping/$vendor_version.compat.cil" \
    "$product/product_sepolicy.cil" "$product/mapping/$vendor_version.cil"; do
    if [ -f "$input" ]; then inputs+=("$input"); fi
done
inputs+=("$vendor_policy/plat_pub_versioned.cil" "$vendor_policy/vendor_sepolicy.cil")
for input in "${inputs[@]}"; do
    if [ ! -r "$input" ]; then printf 'Missing policy source: %s\n' "$input" >&2; exit 1; fi
done
sha256sum "${inputs[@]}" | tee inputs.sha256
time "$compiler" -m -M true -G -N -c 30 -o precompiled_sepolicy -f /dev/null "${inputs[@]}"
sha256sum precompiled_sepolicy | tee precompiled-policy.sha256
for directory in "$platform" "$system_ext" "$product"; do
    if [ -d "$directory" ]; then
        find "$directory" -maxdepth 1 -name '*sha256' -printf '%f\n' | LC_ALL=C sort
    fi
done
