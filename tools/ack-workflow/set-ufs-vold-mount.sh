#!/bin/bash
# Update only private overlay mounts of the identified system and vendor inputs.
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: $0 SYSTEM_OVERLAY VENDOR_OVERLAY" >&2
    exit 2
fi
system=$(realpath -e -- "$1")
vendor=$(realpath -e -- "$2")
for root in "$system" "$vendor"; do
    test "$(findmnt -nro FSTYPE --mountpoint "$root")" = overlay
done
test "$system" != "$vendor"
tools=$(cd -- "$(dirname -- "$0")" && pwd)
rc=$system/system/etc/init/init.tb371fc-native.rc
old_fstab=$system/fstab.tb371fc
vendor_fstab=$vendor/etc/fstab.qcom
alias=$vendor/etc/fstab.tb371fc
ueventd=$vendor/etc/ueventd.rc
for file in "$rc" "$old_fstab" "$vendor_fstab" "$ueventd"; do
    test -f "$file" && test "$(realpath -- "$file")" = "$file"
done
test ! -e "$alias" && test ! -L "$alias"
test "$(cat "$old_fstab")" = '/dev/block/loop2 /data ext4 noatime,nosuid,nodev latemount,wait'
test "$(grep -Fxc '    mount_all /fstab.tb371fc --late' "$rc")" = 1

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -B "$tools/render-native-vendor-fstab.py" "$vendor_fstab" "$work/fstab"
lights_rule=$(tail -n 1 "$tools/ueventd.tb371fc-lights.rc")
existing_lights=$(awk '$1 == "/sys/class/backlight/panel0-backlight" && $2 == "brightness" {
    print $1, $2, $3, $4, $5
}' "$ueventd")
test -z "$existing_lights" || test "$existing_lights" = "$lights_rule"
sed 's|^    mount_all /fstab.tb371fc --late$|    mount_all /vendor/etc/fstab.tb371fc --late|' \
    "$rc" > "$work/init.rc"
grep -Fx '    mount_all /vendor/etc/fstab.tb371fc --late' "$work/init.rc"
test "$(awk '$1 !~ /^#/ && $5 ~ /(^|,)latemount(,|$)/ { print $2 }' "$work/fstab")" = /data

for file in "$rc" "$vendor_fstab" "$ueventd"; do
    touch -r "$file" "$work/$(basename "$file").time"
done
cat "$work/fstab" > "$vendor_fstab"
cat "$work/init.rc" > "$rc"
if [[ -z "$existing_lights" ]]; then
    printf '\n' >> "$ueventd"
    cat "$tools/ueventd.tb371fc-lights.rc" >> "$ueventd"
fi
for file in "$rc" "$vendor_fstab" "$ueventd"; do
    touch -r "$work/$(basename "$file").time" "$file"
done
ln -- "$vendor_fstab" "$alias"
rm -- "$old_fstab"
