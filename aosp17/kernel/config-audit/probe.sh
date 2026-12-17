#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Configuration-only experiments in isolated O= directories after review.sh.
set -euo pipefail
test "$#" -eq 2
src=$(realpath "$1")
root=$(realpath "$2")
cd "$root"
export ARCH=arm64 LLVM=1
test -s report/symbols.tsv
probe() {
    local name=$1
    shift
    mkdir "$name"
    cp replay/.config "$name/.config"
    "$src/scripts/config" --file "$name/.config" "$@"
    make -s -C "$src" O="$root/$name" olddefconfig
    "$src/scripts/diffconfig" replay/.config "$name/.config" > "$name.diff"
    wc -l "$name.diff"
}
probe topology -d NUMA --set-val NR_CPUS 8
probe abi_lsm -e BPF_LSM
probe interfaces -e ANDROID_USB_CONFIGFS_UEVENT -e UHID -e EXFAT_FS -e NLS_UTF8 -e ANON_VMA_NAME
platforms=()
while IFS= read -r key; do
    platforms+=(-d "$key")
done < <(awk -F '\t' '$13 ~ /arm64\/Kconfig.platforms:/ && $3=="y" && $9=="selectable" && $1!="CONFIG_ARCH_QCOM" {print substr($1,8)}' report/symbols.tsv)
test "${#platforms[@]}" -gt 0
probe qcom_only "${platforms[@]}"
grep -Fx 'CONFIG_ARCH_QCOM=y' qcom_only/.config
