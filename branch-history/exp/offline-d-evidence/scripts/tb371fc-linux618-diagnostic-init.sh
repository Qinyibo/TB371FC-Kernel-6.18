#!/bin/busybox sh

bb=/bin/busybox
autoreturn=/bin/tb371fc-autoreturn
if [ -r "$autoreturn" ]; then
    . "$autoreturn"
fi

log()
{
    printf '<6>TB371FC-LINUX618-DIAG: %s\n' "$*" > /dev/kmsg
}

stop()
{
    log "$*"
    while :; do
        "$bb" sleep 60
    done
}

write_attribute()
{
    printf '%s\n' "$2" > "$1" || stop "could not set $1"
}

report()
{
    printf '\nTB371FC-LINUX618-DIAG\nkernel: '
    "$bb" uname -r
    printf 'online CPUs: '
    "$bb" cat /sys/devices/system/cpu/online
    printf 'boot ID: '
    "$bb" cat /proc/sys/kernel/random/boot_id
    printf 'partitions:\n'
    "$bb" cat /proc/partitions
    printf 'interrupts:\n'
    "$bb" cat /proc/interrupts
    printf 'deferred devices:\n'
    if [ -r /sys/kernel/debug/devices_deferred ]; then
        "$bb" cat /sys/kernel/debug/devices_deferred
    else
        printf 'unavailable\n'
    fi
    printf 'dmesg (last 1048576 bytes):\n'
    "$bb" dmesg | "$bb" tail -c 1048576
    if "$bb" grep -qw 'tb371fc.capture-ram=1' /proc/cmdline &&
        [ -r /sys/firmware/fdt ]; then
        printf '\nTB371FC IOMEM BEGIN\n'
        "$bb" cat /proc/iomem
        printf 'TB371FC IOMEM END\nTB371FC FDT BEGIN\n'
        "$bb" base64 /sys/firmware/fdt
        printf 'TB371FC FDT END\n'
    fi
    printf '\nTB371FC-LINUX618-DIAG END\n'
}

log 'entered initramfs'
"$bb" mount -t proc proc /proc || stop 'could not mount proc'
"$bb" mount -t sysfs sysfs /sys || stop 'could not mount sysfs'
if [ -r "$autoreturn" ]; then
    start_autoreturn || restart_board normal
    start_watchdog
fi
"$bb" mount -t debugfs debugfs /sys/kernel/debug || log 'debugfs unavailable'
if "$bb" grep -qw 'tb371fc.report=console' /proc/cmdline; then
    report > /dev/console
fi
"$bb" mount -t configfs configfs /sys/kernel/config || stop 'could not mount configfs'

remaining=30
udc=
while [ "$remaining" -gt 0 ]; do
    for entry in /sys/class/udc/a600000.*; do
        [ -e "$entry" ] || continue
        [ -z "$udc" ] || stop 'found more than one primary UDC'
        udc=$entry
    done
    [ -z "$udc" ] || break
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ -n "$udc" ] || stop 'primary UDC did not register within 30 seconds'

gadget=/sys/kernel/config/usb_gadget/tb371fc-diag
config=$gadget/configs/c.1
acm_function=$gadget/functions/acm.usb0
"$bb" mkdir -p "$gadget/strings/0x409" "$config/strings/0x409" "$acm_function" ||
    stop 'could not create CDC ACM gadget'
write_attribute "$gadget/idVendor" 0x1d6b
write_attribute "$gadget/idProduct" 0x0104
write_attribute "$gadget/bDeviceClass" 0x02
write_attribute "$gadget/bDeviceSubClass" 0x02
write_attribute "$gadget/strings/0x409/manufacturer" 'TB371FC Kernel Evolution'
write_attribute "$gadget/strings/0x409/product" 'TB371FC LINUX618 diagnostics'
write_attribute "$gadget/strings/0x409/serialnumber" 'TB371FC-LINUX618-DIAG'
write_attribute "$config/strings/0x409/configuration" 'Diagnostics'
"$bb" ln -s "$acm_function" "$config/acm.usb0" || stop 'could not link CDC ACM function'
write_attribute "$gadget/UDC" "${udc##*/}"
log "CDC ACM bound to ${udc##*/}"

# test-082: low-rate diagnostic beacon on the same console.  It is started here,
# after the gadget is live, so it covers the whole Stage-2/Android window and
# never needs adbd.  Its kmsg copies are level 3 (see the script header); the
# console write itself is direct and unaffected by dmesg -n.
if [ -x /bin/los23-diag-beacon.sh ]; then
    TB371FC_DIAG_STATE=/tmp TB371FC_DIAG_TAG=stage2 \
    TB371FC_DIAG_FALLBACK=/tmp/tb371fc-diag-beacon.log \
        /bin/los23-diag-beacon.sh >/dev/null 2>&1 &
    printf '<3>TB371FC_DIAG_BEACON_STARTED pid=%s\n' "$!" > /dev/kmsg
else
    printf '<3>TB371FC_DIAG_BEACON_MISSING\n' > /dev/kmsg
fi

create_serial_node()
{
    [ -c /dev/ttyGS0 ] && return 0
    read -r device_number < /sys/class/tty/ttyGS0/dev || return 1
    case "$device_number" in *:*) ;; *) return 1 ;; esac
    major=${device_number%:*}
    minor=${device_number#*:}
    case "$major" in ''|*[!0-9]*) return 1 ;; esac
    case "$minor" in ''|*[!0-9]*) return 1 ;; esac
    "$bb" mknod -m 0600 /dev/ttyGS0 c "$major" "$minor"
}

while :; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then
        if [ -r "$autoreturn" ]; then
            serve_diagnostics || log 'CDC command session ended'
            "$bb" sleep 1
            continue
        fi
        report > /dev/tb371fc-report
        "$bb" timeout -s KILL 25 "$bb" sh -c \
            'exec /bin/busybox cat /dev/tb371fc-report > /dev/ttyGS0' || :
    fi
    "$bb" sleep 5
done
