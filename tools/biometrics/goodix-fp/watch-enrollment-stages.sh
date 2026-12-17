#!/usr/bin/env bash
# Passive, hash-specific Goodix enrollment stage recorder. Never calls the HAL.
set -euo pipefail
case "${1:-}" in
    --check)
        [ "$#" -eq 1 ] || exit 2
        seconds=0
        ;;
    --watch)
        [ "$#" -eq 2 ] && [[ "$2" =~ ^[1-9][0-9]{0,2}$ ]] || exit 2
        seconds="$2"
        (( seconds <= 180 )) || exit 2
        ;;
    *)
        printf 'Usage: %s --check | --watch seconds (1–180)\n' "$0" >&2
        exit 2
        ;;
esac

"${ADB:-adb}" -d shell sh -s "$seconds" <<'DEVICE'
set -eu
seconds="$1"
[ "$(getprop ro.boot.hardware)" = tb371fc ]
lib=/vendor/lib64/libgf_hal.so
[ "$(sha256sum "$lib" | cut -d' ' -f1)" = 28f75af7a91ee8031cb1166a17b0529ffb521bf68c6351bc17a5c25a7ad2a5d8 ]
svc=android.hardware.biometrics.fingerprint@2.1-service
pid="$(pidof "$svc")"
case "$pid" in ''|*[!0-9]*) exit 3 ;; esac
cd /sys/kernel/tracing
grp="tb371enroll_$$"
inst="instances/$grp"
mkdir "$inst"
added=""
cleanup() {
    if [ -e "$inst/events/$grp/enable" ]; then echo 0 > "$inst/events/$grp/enable" || :; fi
    rmdir "$inst" || :
    for event in $added; do echo "-:$grp/$event" >> uprobe_events || :; done
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Save and group changes can be on different HAL threads.
grep -qE '(^|[[:space:]])(\[global\]|global)([[:space:]]|$)' "$inst/trace_clock"
echo global > "$inst/trace_clock"
grep -Fq '[global]' "$inst/trace_clock"
[ -w "$inst/set_event_pid" ]
set --
for task in /proc/"$pid"/task/[0-9]*; do
    [ -d "$task" ] || continue
    set -- "$@" "${task##*/}"
done
[ "$#" -gt 0 ]
printf '%s\n' "$*" > "$inst/set_event_pid"
if [ -w "$inst/options/event-fork" ]; then echo 1 > "$inst/options/event-fork"; fi

probe() {
    event="$1"; shift
    printf 'p:%s/%s %s\n' "$grp" "$event" "$*" >> uprobe_events
    added="$added $event"
}
probe enroll_save "$lib:0x1c92c" 'rc=%x0:s32'
probe group_begin "$lib:0x16658"
probe direct_status "$lib:0x1a728" 'rc=%x0:s32'
probe direct_count "$lib:0x1a80c" 'count=%x23:u32'
probe callback_status "$lib:0x1a8d0" 'rc=%x0:s32'
probe callback_count "$lib:0x1a9a4" 'count=%x8:u32'

if [ "$seconds" -eq 0 ]; then
    echo probes_registered=6
else
    echo 1 > "$inst/events/$grp/enable"
    echo "READY watch_seconds=$seconds passive_only"
    sleep "$seconds"
    echo 0 > "$inst/events/$grp/enable"
    drops="$(awk '/(overrun|dropped events):/ {seen=1; lost+=($NF+0)} END {if (!seen) exit 1; print lost}' "$inst"/per_cpu/cpu*/stats)" || drops=unknown
    if [ "$(pidof "$svc" || true)" != "$pid" ]; then
        echo 'capture=invalid_hal_process_changed'
    elif [ "$drops" != 0 ]; then
        echo "capture=inconclusive lost_events=$drops"
    else
        # Emit only event labels and numeric status/count; never raw trace data.
        awk '
          /(enroll_save|group_begin|direct_status|direct_count|callback_status|callback_count):/ {
            if (!match($0,/(enroll_save|group_begin|direct_status|direct_count|callback_status|callback_count):/)) next
            event=substr($0,RSTART,RLENGTH-1)
            value=""
            if (match($0,/(rc|count)=-?[0-9]+/)) value=substr($0,RSTART,RLENGTH)
            printf "%s%s%s\n",event,(value==""?"":" "),value
          }
        ' "$inst/trace"
    fi
fi
cleanup
trap - EXIT
[ ! -e "$inst" ] && ! grep -Fq "$grp/" uprobe_events
echo probes=removed
DEVICE
