#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
image=$base/transport/system.raw
install -d "$base/adb-audit"
cd "$base/adb-audit"
for name in init.rc init.usb.rc init.usb.configfs.rc; do
    debugfs -R "dump /system/etc/init/hw/$name $name" "$image"
done
debugfs -R 'ls -p /system/apex' "$image" > apex-list.txt
debugfs -R 'ls -p /system/etc/init' "$image" > init-list.txt
debugfs -R 'dump /system/build.prop build.prop' "$image"
for path in init.rc init.usb.rc init.usb.configfs.rc; do
    printf '\n[%s]\n' "$path"
    grep -n -E 'adbd|usb-ffs|sys\.usb\.controller|mount configfs|/config/usb_gadget/g1|/dev/ttyGS|on post-fs' "$path" | head -35
done
grep -E 'ro\.build\.version\.sdk=|ro\.build\.type=|ro\.debuggable=' build.prop
grep -i adb apex-list.txt init-list.txt || :
dump.erofs --help | head -35
