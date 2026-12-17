#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu

printf 'online_cpus='
cat /sys/devices/system/cpu/online
printf 'nmi_watchdog='
cat /proc/sys/kernel/nmi_watchdog
printf 'watchdog_thresh='
cat /proc/sys/kernel/watchdog_thresh
printf 'watchdog_cpumask='
cat /proc/sys/kernel/watchdog_cpumask
cat /proc/cmdline
dmesg | grep -iE 'Pseudo-NMIs|NMI watchdog|hw perfevents|arm-pmu' || :

for sample in before after; do
    printf '%s uptime=' "$sample"
    cat /proc/uptime
    grep -iE 'arm-pmu|backtrace interrupts' /proc/interrupts || :
    if [ "$sample" = before ]; then
        sleep 6
    fi
done

[ "$(cat /proc/sys/kernel/nmi_watchdog)" = 1 ]
[ "$(cat /proc/sys/kernel/watchdog_thresh)" = 4 ]
