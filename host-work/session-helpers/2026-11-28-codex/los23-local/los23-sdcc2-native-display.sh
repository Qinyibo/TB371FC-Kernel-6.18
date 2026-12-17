# Graphics bring-up before Android starts its allocator and Composer.
"$bb" insmod /bin/tb371fc-ktz8866.ko 2>/dev/kmsg ||
    abort_transfer 'could not load the matching Tianma backlight module'
"$bb" insmod /bin/panel-novatek-nt36523.ko 2>/dev/kmsg ||
    abort_transfer 'could not load the matching Tianma panel module'
remaining=12
while [ "$remaining" -gt 0 ]; do
    for connector in /sys/class/drm/card*-DSI-*; do
        [ -r "$connector/status" ] || continue
        read -r state < "$connector/status" || continue
        [ "$state" = connected ] || continue
        read -r mode < "$connector/modes" || continue
        sd_report "Android DRM before first stage connector=${connector##*/} mode=$mode"
        break 2
    done
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ "$remaining" -gt 0 ] || sd_report 'Android DRM connector still unavailable before first stage'
