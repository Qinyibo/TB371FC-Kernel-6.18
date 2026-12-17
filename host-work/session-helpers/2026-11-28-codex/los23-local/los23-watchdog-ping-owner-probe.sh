#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Change the bark lead time after Android owns the device. Keep the bite at 30 s.
set -eu

[ "$#" = 1 ]
[ "$(id -u)" = 0 ]
[ "$(getprop ro.adb.secure)" = 1 ]
grep -Fxq /TB371FC-LOS23/vendor-074.raw /sys/block/loop1/loop/backing_file
[ "$(cat /sys/class/watchdog/watchdog0/state)" = active ]
[ "$(cat /sys/class/watchdog/watchdog0/timeout)" = 30 ]

pid=$(pidof watchdogd)
case "$pid" in ''|*[!0-9]*) exit 2 ;; esac
for entry in "/proc/$pid/fd/"*; do
    device=$(readlink "$entry") || continue
    case "$device" in /dev/watchdog|/dev/watchdog0) ;; *) continue ;; esac
    printf 'watchdog_owner=%s fd=%s device=%s uptime=' "$pid" "${entry##*/}" "$device"
    cat /proc/uptime
    "$1" --borrow "$pid" "${entry##*/}" "$device"
    [ "$(cat /sys/class/watchdog/watchdog0/timeout)" = 30 ]
    [ "$(cat /sys/class/watchdog/watchdog0/pretimeout)" = 15 ]
    cat /proc/interrupts | grep -i wdt_bark || :
    exit 0
done
printf '%s\n' 'Android watchdog descriptor was not found' >&2
exit 3
