#!/bin/busybox sh

bb=/bin/busybox
loaded=/sys/kernel/kexec_loaded
state=/payload
mode=${1:---load-only}
gadget=/sys/kernel/config/usb_gadget/tb371fc-diag

report()
{
    printf '<6>TB371FC USB gadget report: %s\n' "$*" > /dev/kmsg
}

unload_payload()
{
    if ! /sbin/kexec -u || ! read -r status < "$loaded" || [ "$status" != 0 ]; then
        report '6.18 diagnostic kexec unload was not confirmed'
        return 1
    fi
    report '6.18 diagnostic kexec_loaded=0 after unload'
}

host_configured()
{
    read -r udc < "$gadget/UDC" 2>/dev/null || return 1
    case "$udc" in a600000.*) ;; *) return 1 ;; esac
    read -r usb_state < "/sys/class/udc/$udc/state" 2>/dev/null &&
        [ "$usb_state" = configured ]
}

# The 4.19 msm_watchdog bites about 14 s after its last pet. Nothing pets it
# once kexec leaves 4.19, so the handoff disables it first.
disable_watchdog()
{
    found=
    for node in /sys/bus/platform/drivers/msm_watchdog/*/disable; do
        [ -e "$node" ] || continue
        found=1
        printf '1\n' > "$node" 2>/dev/null || return 1
        read -r state < "$node" 2>/dev/null && [ "$state" = 1 ] || return 1
    done
    if [ -n "$found" ]; then
        watchdog_state=disabled
        return 0
    fi
    # watchdog_v2.enable=0 leaves the driver unbound and the timer unstarted.
    "$bb" grep -q 'watchdog_v2\.enable=0' /proc/cmdline || return 1
    watchdog_state='not started (watchdog_v2.enable=0)'
}

report_watchdog_log()
{
    "$bb" dmesg | "$bb" grep -i -E 'wdog|watchdog' | "$bb" tail -n 6 |
        while IFS= read -r line; do
            report "4.19 log: $line"
        done
}

case "$mode" in --load-only|--handoff) ;; *) exit 2 ;; esac
count=30
while [ "$count" -gt 0 ] && [ ! -r "$loaded" ]; do
    "$bb" sleep 1
    count=$((count - 1))
done
if ! read -r status < "$loaded" || [ "$status" != 0 ]; then
    report 'kexec load check requires an available, empty slot in memory'
    exit 1
fi

cd "$state" || exit 1
if ! "$bb" sha256sum -c SHA256SUMS >/dev/null || ! read -r cmdline < cmdline; then
    report '6.18 diagnostic payload verification failed'
    exit 1
fi
if ! /sbin/kexec -c -l ./Image --dtb=./board.dtb --initrd=./initramfs.cpio.gz --append="$cmdline"; then
    report '6.18 diagnostic kexec load failed'
    exit 1
fi
if ! read -r status < "$loaded" || [ "$status" != 1 ]; then
    report '6.18 diagnostic kexec load was not confirmed'
    exit 1
fi
report '6.18 diagnostic kexec_loaded=1'
if [ "$mode" = --load-only ]; then
    unload_payload
    exit $?
fi

count=45
while [ "$count" -gt 0 ] && ! host_configured; do
    "$bb" sleep 1
    count=$((count - 1))
done
if ! host_configured; then
    report '6.18 handoff cancelled: USB host did not configure CDC ACM'
    unload_payload
    exit 1
fi

if ! disable_watchdog; then
    report '6.18 handoff cancelled: MSM apps watchdog could not be disabled'
    report_watchdog_log
    unload_payload
    exit 1
fi
report "6.18 handoff: MSM apps watchdog $watchdog_state"
report '6.18 handoff armed: disconnecting USB and executing kexec in 12 seconds'
"$bb" sleep 12
if ! host_configured || ! printf '\n' > "$gadget/UDC"; then
    report '6.18 handoff cancelled: could not disconnect the configured USB gadget'
    unload_payload
    exit 1
fi
"$bb" sleep 2

/sbin/kexec -e
result=$?
report "6.18 handoff returned unexpectedly (kexec status $result)"
if ! printf '%s\n' "$udc" > "$gadget/UDC"; then
    report '4.19 CDC ACM rebind failed after handoff returned'
fi
unload_payload
exit 1
