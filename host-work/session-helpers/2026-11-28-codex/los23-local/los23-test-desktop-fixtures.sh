#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Temporary fixtures for the isolated SD/RAM test guest.
set -eu

[ "$(id -u)" = 0 ]
[ "$(getprop ro.adb.secure)" = 1 ]
[ "$(getprop ro.boot.flash.locked)" = 0 ]
[ "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)" ]
grep -Fxq /TB371FC-LOS23/vendor-074.raw /sys/block/loop1/loop/backing_file
grep -q '^/dev/block/loop2 /data ext4 rw' /proc/mounts
case "$(cat /sys/block/loop2/loop/backing_file)" in
    /tb371fc-images/data.raw|/data.raw) ;;
    *) exit 2 ;;
esac
for disk in /sys/class/block/sd[a-f]/ro; do [ "$(cat "$disk")" = 1 ]; done

ram=$(mktemp -d /data/local/tmp/tb371fc-desktop.XXXXXX)
parent=/dev/block/bootdevice
target=$parent/by-name/frp
[ "$(getprop ro.frp.pst)" = "$target" ]
[ ! -e "$parent" ] && [ ! -L "$parent" ]
scratch=$ram/pdb-test.raw
truncate -s 524288 "$scratch"
loop=$(losetup -f -s "$scratch")
case "$loop" in /dev/block/loop[0-9]*) ;; *) exit 3 ;; esac
loop_sysfs=/sys/class/block/${loop##*/}
[ "$(cat "$loop_sysfs/loop/backing_file")" = "$scratch" ]
[ "$(cat "$loop_sysfs/size")" = 1024 ]
# system_server runs as system; this group grant applies only to the new RAM loop.
chown 0:1000 "$loop"
chmod 0660 "$loop"
mkdir -m 0755 "$parent" "$parent/by-name"
ln -s "$loop" "$target"
printf 'pdb_scratch_attached=%s -> %s uptime=' "$target" "$loop"
cat /proc/uptime
cat "$loop_sysfs/loop/backing_file"
stat -c '%a:%u:%g %n' "$loop"

base=/sys/class/backlight
registered=$(readlink -f "$base/5-0011")
case "$registered" in /sys/devices/*/5-0011/backlight/5-0011) ;; *) exit 4 ;; esac
[ ! -e "$base/panel0-backlight" ]
[ "$(cat "$registered/max_brightness")" = 2047 ]
brightness=$registered/brightness
[ "$(stat -c '%a:%u:%g' "$brightness")" = 644:0:0 ]
pid=$(getprop init.svc_debug_pid.vendor.light-qti)
[ "$(awk '/^Uid:/ {print $2}' /proc/$pid/status)" = 1000 ]
[ "$(awk '/^Gid:/ {print $2}' /proc/$pid/status)" = 1000 ]
view=$ram/lights-class
mkdir -m 0755 "$view"
for entry in "$base"/*; do ln -s "$(readlink -f "$entry")" "$view/${entry##*/}"; done
ln -s "$registered" "$view/panel0-backlight"
mount -o bind "$view" "$base"
[ "$(stat -c '%d:%i' "$base/panel0-backlight/brightness")" = "$(stat -c '%d:%i' "$brightness")" ]
chown 0:1000 "$brightness"
chmod 0664 "$brightness"
printf 'lights_alias_ready uptime='
cat /proc/uptime
stat -c '%a:%u:%g %n' "$brightness"
