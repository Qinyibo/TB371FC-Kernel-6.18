#!/bin/busybox sh
# Run before Android changes mounts. Only read kernel counters and log to kmsg.
bb=/bin/busybox
last_reads=
stalled=0
dumped=0
while :; do
    IFS=' ' read -r uptime _ < /proc/uptime || exit 1
    sample=
    reads=
    pending=0
    while read -r major minor name rd _ rsec _ wr _ wsec _ inflight _; do
        case "$name" in
            mmcblk0|mmcblk0p1|loop0|loop1|loop2)
                sample="$sample $name=$rd,$rsec,$wr,$wsec,$inflight"
                if [ "$name" = loop0 ]; then
                    reads=$rd
                    pending=$inflight
                fi
                ;;
        esac
    done < /proc/diskstats
    for name in brightness actual_brightness bl_power; do
        path="/sys/class/backlight/panel0-backlight/$name"
        if [ -r "$path" ] && read -r value < "$path"; then
            sample="$sample $name=$value"
        fi
    done
    printf '<6>TB371FC_NATIVE_IO up=%s%s\n' "$uptime" "$sample" > /dev/kmsg

    if [ "$pending" -gt 0 ] && [ "$reads" = "$last_reads" ]; then
        stalled=$((stalled + 1))
        if [ "$stalled" -ge 5 ] && [ "$dumped" = 0 ] && [ -w /proc/sysrq-trigger ]; then
            dumped=1
            printf '<4>TB371FC_NATIVE_IO up=%s loop0 stalled, collecting blocked task stacks\n' "$uptime" > /dev/kmsg
            printf 'w' > /proc/sysrq-trigger
        fi
    else
        stalled=0
    fi
    last_reads=$reads
    "$bb" sleep 2
done
