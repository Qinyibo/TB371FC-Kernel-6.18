#!/bin/bash
# Match the first-stage Android DT fstab to the USB-staged EROFS system.
set -euo pipefail

if [[ $# -ne 2 || ! -f "$1" || -e "$2" ]]; then
    echo "Usage: $0 INPUT_DTB NEW_OUTPUT_DTB" >&2
    exit 2
fi

node=/firmware/android/fstab/system
test "$(fdtget -ts "$1" "$node" dev)" = /dev/block/loop0
test "$(fdtget -ts "$1" "$node" type)" = ext4
test "$(fdtget -ts "$1" "$node" mnt_flags)" = ro,noload

cp -- "$1" "$2"
chmod u+w -- "$2"
fdtput -ts "$2" "$node" type erofs
fdtput -ts "$2" "$node" mnt_flags ro
test "$(fdtget -ts "$2" "$node" type)" = erofs
test "$(fdtget -ts "$2" "$node" mnt_flags)" = ro
