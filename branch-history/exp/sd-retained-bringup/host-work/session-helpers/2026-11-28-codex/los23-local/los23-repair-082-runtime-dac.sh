#!/system/bin/sh
# Temporary recovery qualification for the 082 RAM fixtures.
set -eu

test "$(id -u)" = 0
test "$(getprop ro.boot.hardware)" = tb371fc
test "$(getprop ro.adb.secure)" = 1

backlight=/sys/class/backlight
grep -F " /local/tmp/tb371fc-lights $backlight " /proc/self/mountinfo |
    grep -F ' - ext4 /dev/block/loop2 '
test "$(stat -Lc %a:%u:%g "$backlight/panel0-backlight/brightness")" = 664:0:1000
test "$(stat -Lc %d:%i "$backlight/panel0-backlight/brightness")" = \
     "$(stat -Lc %d:%i "$backlight/5-0011/brightness")"

block=/dev/block/bootdevice
names=$block/by-name
test -d "$block" && test ! -L "$block"
test -d "$names" && test ! -L "$names"
test -L "$names/frp"
fixture=$(readlink -f "$names/frp")
case "$fixture" in /dev/block/loop[0-9]*) ;; *) exit 3 ;; esac
test -b "$fixture"
test "$(stat -Lc %a:%u:%g "$fixture")" = 660:0:1000
backing=$(cat "/sys/class/block/${fixture##*/}/loop/backing_file")
case "$backing" in /data/local/tmp/tb371fc-pdb.*/pdb-test.raw) ;; *) exit 3 ;; esac
grep -F ' / /data ' /proc/self/mountinfo | grep -F ' - ext4 /dev/block/loop2 '
for node in /sys/class/block/sd*/ro; do
    IFS= read -r read_only < "$node"
    test "$read_only" = 1
done

cat /proc/uptime
stat -Lc '%a %u %g %n' "$backlight" "$block" "$names"
chmod 0755 "$backlight"
chmod 0711 "$block" "$names"
stat -Lc '%a %u %g %n' "$backlight" "$block" "$names"
