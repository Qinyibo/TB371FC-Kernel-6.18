#!/bin/busybox sh

bb=/bin/busybox

log()
{
    if [ "${1:-}" = '--stdout' ]; then
        shift
        printf '%s\n' "$*"
        return
    fi
    printf '<6>TB371FC USB gadget report: %s\n' "$*" > /dev/kmsg
}

report_endpoint()
{
    for entry in /sys/bus/pci/devices/0000:*; do
        [ -r "$entry/vendor" ] && [ -r "$entry/device" ] || continue
        read -r vendor < "$entry/vendor" && read -r device < "$entry/device" || continue
        [ "$vendor:$device" = '0x17cb:0x1101' ] || continue
        read -r subsystem_vendor < "$entry/subsystem_vendor" || return 1
        read -r subsystem < "$entry/subsystem_device" || return 1
        log "$@" "QCA6390 PCIe device ${entry##*/}: $vendor:$device subsystem $subsystem_vendor:$subsystem"
        return 0
    done
    return 1
}

if [ "${1:-}" = '--stdout' ]; then
    report_endpoint --stdout
    exit $?
fi

remaining=20
while [ "$remaining" -gt 0 ] && [ ! -d /sys/bus/pci/devices ]; do
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
if [ ! -d /sys/bus/pci/devices ]; then
    log 'PCIe sysfs unavailable'
    exit 1
fi
if ! "$bb" insmod /test/pci-pwrctrl-pwrseq.ko; then
    log 'PCIe power-control module failed to load'
    exit 1
fi

remaining=60
while [ "$remaining" -gt 0 ]; do
    if report_endpoint; then
        exit 0
    fi
    "$bb" sleep 1
    remaining=$((remaining - 1))
done

log 'No QCA6390 PCIe endpoint enumerated on domain 0000 within 60 seconds'
"$bb" dmesg | "$bb" grep -Ei 'pcie|pwrseq|qca6390' | "$bb" tail -n 8 |
    while IFS= read -r line; do log "$line"; done
