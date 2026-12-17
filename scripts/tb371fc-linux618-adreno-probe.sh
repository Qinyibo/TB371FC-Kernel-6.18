#!/bin/busybox sh

bb=/bin/busybox

log()
{
    printf '<6>TB371FC USB gadget report: %s\n' "$*" > /dev/kmsg
}

remaining=60
while [ "$remaining" -gt 0 ]; do
    render=
    for entry in /dev/dri/renderD*; do
        [ -c "$entry" ] || continue
        [ -z "$render" ] || { log 'Multiple DRM render nodes, GPU probe skipped'; exit 1; }
        render=$entry
    done
    [ -z "$render" ] || break
    "$bb" sleep 1
    remaining=$((remaining - 1))
done

if [ -z "$render" ]; then
    log 'No DRM render node available within 60 seconds'
elif "$bb" timeout -s KILL 15 "$bb" sh -c 'exec 3<>"$1"' sh "$render"; then
    log "Opened $render to trigger Adreno initialization. Rendering remains untested."
else
    log "DRM render open failed or timed out: $render"
fi

"$bb" dmesg | "$bb" grep -Ei 'adreno|(^|[^[:alnum:]])gmu([^[:alnum:]]|$)|a650' | "$bb" tail -n 8 |
    while IFS= read -r line; do log "$line"; done
