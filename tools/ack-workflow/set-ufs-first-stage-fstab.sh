#!/bin/bash
# Keep the DT and ramdisk views of first-stage Android mounts in sync.
set -euo pipefail

if [[ $# != 2 && $# != 3 ]]; then
    echo "Usage: $0 USB_BOOT_DTB NEW_OUTPUT_DIRECTORY [NATIVE_VENDOR_FSTAB]" >&2
    exit 2
fi
source_dtb=$(realpath -e -- "$1")
out=$2
tool_dir=$(cd -- "$(dirname -- "$0")" && pwd)
fstab=$tool_dir/fstab.tb371fc.ufs-first-stage
base=/firmware/android/fstab
vbmeta_node=/firmware/android/vbmeta
vbmeta_parts=vbmeta,vbmeta_system,boot

test "$(fdtget -ts "$source_dtb" "$base/system" dev)" = /dev/block/loop0
test "$(fdtget -ts "$source_dtb" "$base/vendor" dev)" = /dev/block/loop1
test "$(fdtget -ts "$source_dtb" "$base/misc" dev)" = /dev/block/loop3
# First-stage init needs metadata before vendor is readable. Use the verified
# read-only row unless the caller supplies the matching writable vendor row.
if [[ $# = 3 ]]; then
    metadata=$(awk '$1 !~ /^#/ && $2 == "/metadata" { print }' "$3")
    expected_metadata='/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount'
    test "$metadata" = "$expected_metadata"
fi
mkdir -- "$out"
cp -- "$source_dtb" "$out/board.dtb"
if [[ $# = 3 ]]; then
    awk -v metadata="$metadata" '$2 == "/metadata" { print metadata; next } { print }' \
        "$fstab" > "$out/fstab.tb371fc"
else
    cp -- "$fstab" "$out/fstab.tb371fc"
fi
chmod u+w "$out/board.dtb"
# First-stage uevent replay needs the physical AVB partitions before ueventd starts.
fdtput -p -ts "$out/board.dtb" "$vbmeta_node" parts "$vbmeta_parts"
test "$(fdtget -ts "$out/board.dtb" "$vbmeta_node" parts)" = "$vbmeta_parts"
fdtput -c "$out/board.dtb" "$base/metadata"

while read -r dev point fs options flags; do
    [[ -n $dev && $dev != \#* ]] || continue
    node="$base/${point#/}"
    fdtput -ts "$out/board.dtb" "$node" dev "$dev"
    fdtput -ts "$out/board.dtb" "$node" type "$fs"
    fdtput -ts "$out/board.dtb" "$node" mnt_flags "$options"
    fdtput -ts "$out/board.dtb" "$node" fsmgr_flags "$flags"
    test "$(fdtget -ts "$out/board.dtb" "$node" dev)" = "$dev"
    test "$(fdtget -ts "$out/board.dtb" "$node" type)" = "$fs"
    test "$(fdtget -ts "$out/board.dtb" "$node" mnt_flags)" = "$options"
    test "$(fdtget -ts "$out/board.dtb" "$node" fsmgr_flags)" = "$flags"
done < "$out/fstab.tb371fc"
