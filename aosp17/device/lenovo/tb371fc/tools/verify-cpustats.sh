#!/usr/bin/env bash
# Host-side, root ADB only. Pass the arm64 build of cpustats-progress.c.
set -euo pipefail
probe=${1:?expected path to the Android cpustats-progress executable}
serial=${ANDROID_SERIAL:-<DEVICE-SERIAL>}
bridge=${ADB:-adb}
adb_cmd() { timeout 75 "$bridge" -s "$serial" "$@"; }
shell() { adb_cmd shell -T "$@" | sed 's/\r$//'; }
[[ $serial == <DEVICE-SERIAL> && $(shell getprop ro.serialno) == "$serial" ]]
[[ $(shell getprop ro.product.device) == tb371fc && $(shell id -u) == 0 ]]
shell 'set -eu
test "$(getprop sys.boot_completed)" = 1
state=$(getprop init.svc.cpustatsd)
echo "init.svc.cpustatsd=$state"
test "$state" = running
test -z "$(getprop init.svc.vendor.cpustatsd)"
test "$(cat /sys/devices/system/cpu/online)" = 0-7
test -s /sys/kernel/btf/vmlinux
grep -E "^service +cpustatsd +/system/bin/cpustatsd([[:space:]]|$)" /system/etc/init/cpustats.rc
for root in /vendor /odm; do
    test ! -e "$root/bin/cpustatsd"
    if test -d "$root/etc/init"; then
        if grep -rnE "^[[:space:]]*service[[:space:]]+((vendor[.])?cpustatsd([[:space:]]|$)|[^[:space:]]+[[:space:]]+[^[:space:]]*/cpustatsd([[:space:]]|$))" "$root/etc/init"; then
            echo "Stale CPU stats service" >&2
            exit 1
        else
            test "$?" = 1
        fi
    fi
done'
pid=$(shell pidof cpustatsd)
[[ $pid =~ ^[0-9]+$ && $(shell readlink "/proc/$pid/exe") == /system/bin/cpustatsd ]]
boot=$(shell cat /proc/sys/kernel/random/boot_id)
dir=$(shell mktemp -d /dev/cpustats-check.XXXXXXXX)
[[ $dir =~ ^/dev/cpustats-check\.[[:alnum:]]{8}$ ]]
trap 'shell "set -e; rm -f $dir/read; rmdir $dir"' EXIT
adb_cmd push "$probe" "$dir/read"
sha=$(sha256sum "$probe")
[[ $(shell sha256sum "$dir/read") == "${sha%% *}  $dir/read" ]]
shell "chmod 700 $dir/read && $dir/read $pid"
[[ $(shell cat /proc/sys/kernel/random/boot_id) == "$boot" ]]
[[ $(shell pidof cpustatsd) == "$pid" && $(shell getprop init.svc.cpustatsd) == running ]]
printf 'AOSP cpustatsd stable pid=%s boot=%s\n' "$pid" "$boot"
