#!/bin/busybox sh
set -eu

bb=/bin/busybox
trace=/sys/kernel/tracing
disk=/dev/loop0
fixture=/tb371fc-bdev-fixture.raw
mountpoint=/mnt/bdev-probe

report()
{
    printf '<6>TB371FC_NATIVE_BDEV %s\n' "$*" > /dev/kmsg
}

read -r online < /sys/devices/system/cpu/online
[ "$online" = 0-7 ] || { report "Unexpected online CPUs: $online"; exit 1; }
[ ! -e /sys/class/block/loop0/loop/backing_file ] || exit 1
"$bb" mkdir "$mountpoint"
"$bb" mount -t tracefs -o nosuid,nodev,noexec tracefs "$trace"

"$bb" sha256sum "$fixture" > /dev/bdev-probe.sha256
"$bb" losetup -r "$disk" "$fixture"
read -r ro < /sys/class/block/loop0/ro
[ "$ro" = 1 ] || exit 1
read -r actual < /sys/class/block/loop0/loop/backing_file
[ "$actual" = "$fixture" ] || exit 1

for iteration in 1 2 3; do
    "$bb" mount -t ext4 -o ro,noload,noatime,nosuid,nodev,noexec "$disk" "$mountpoint"
    "$bb" grep -F " $mountpoint ext4 ro," /proc/mounts > /dev/kmsg
    for cpu in 0 1 2 3 4 5 6 7; do
        mask=$(printf '%x' "$((1 << cpu))")
        "$bb" taskset "$mask" "$bb" ls -lR "$mountpoint/cpu$cpu" > /dev/null
    done
    printf '0\n' > "$trace/tracing_on"
    : > "$trace/trace"
    printf '1\n' > "$trace/events/csd/csd_queue_cpu/enable"
    printf '1\n' > "$trace/events/csd/csd_function_entry/enable"
    printf '1\n' > "$trace/events/csd/csd_function_exit/enable"
    printf '1\n' > "$trace/tracing_on"
    report "iteration=$iteration umount begin"
    "$bb" taskset 1 "$bb" umount "$mountpoint"
    printf '0\n' > "$trace/tracing_on"
    report "iteration=$iteration umount returned"
    if "$bb" grep -F 'func=invalidate_bh_lru' "$trace/trace" > /dev/bdev-probe.trace; then
        while IFS= read -r line; do
            report "iteration=$iteration $line"
        done < /dev/bdev-probe.trace
    else
        report "iteration=$iteration no matching CSD records"
    fi
done
"$bb" losetup -d "$disk"
"$bb" sha256sum -c /dev/bdev-probe.sha256 > /dev/kmsg
report "finished with read-only loop"
