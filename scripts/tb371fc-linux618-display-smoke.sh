#!/bin/busybox sh

bb=/bin/busybox
fb=/sys/class/graphics/fb0

log()
{
    printf '<6>TB371FC USB gadget report: %s\n' "$*" > /dev/kmsg
}

paint_frame()
{
    attempts=45
    while [ "$attempts" -gt 0 ]; do
        [ -c /dev/fb0 ] && [ -r "$fb/stride" ] && break
        "$bb" sleep 1
        attempts=$((attempts - 1))
    done
    if [ ! -c /dev/fb0 ] || ! read -r name < "$fb/name" ||
       ! read -r size < "$fb/virtual_size" || ! read -r bpp < "$fb/bits_per_pixel" ||
       ! read -r stride < "$fb/stride"; then
        log 'MSM framebuffer unavailable'
        return
    fi
    if [ "$name" != msmdrmfb ] || [ "$size" != 2944,1840 ] ||
       [ "$bpp" != 32 ] || [ "$stride" != 11776 ]; then
        log "Unexpected framebuffer: name=$name size=$size bpp=$bpp stride=$stride"
        return
    fi
    if "$bb" dd if=/test/colorbars.xrgb8888 of=/dev/fb0 bs=11776 count=1840 2>/dev/null; then
        log '2944x1840 color bars sent to MSM fb0. Check both halves on the screen.'
    else
        log 'Framebuffer write failed'
    fi
}

sample_touch()
{
    attempts=25
    while [ "$attempts" -gt 0 ]; do
        event=
        for entry in /sys/class/input/event*; do
            [ -r "$entry/device/name" ] || continue
            read -r input_name < "$entry/device/name" || continue
            [ "$input_name" = NVTCapacitiveTouchScreen ] || continue
            [ -z "$event" ] || { log 'Multiple Novatek touch event nodes'; return; }
            event=/dev/input/${entry##*/}
        done
        [ -n "$event" ] && [ -c "$event" ] && break
        "$bb" sleep 1
        attempts=$((attempts - 1))
    done
    if [ -z "$event" ] || [ ! -c "$event" ]; then
        log 'Novatek touch event node unavailable'
        return
    fi

    log 'Novatek input ready. Touch now for a 15-second input sample.'
    sample=/dev/tb371fc-touch-sample
    "$bb" timeout -s KILL 15 "$bb" dd if="$event" of="$sample" bs=24 count=8 2>/dev/null || :
    if [ ! -s "$sample" ]; then
        log 'No touch events sampled'
        return
    fi
    bytes=$("$bb" wc -c < "$sample")
    log "Recorded $bytes bytes of ARM64 evdev data (up to eight 24-byte events)"
    offset=16
    while [ $((offset + 8)) -le "$bytes" ]; do
        words=$("$bb" od -An -tx2 -j "$offset" -N 8 "$sample")
        log "touch type/code/value words:$words"
        offset=$((offset + 24))
    done
}

paint_frame
if [ -d /lib/firmware ]; then
    sample_touch
fi
