#!/system/bin/sh
# Run from an already-authorized Android shell. No settings, sysfs or partition writes.
set -eu
umask 077
dir=$(mktemp -d /data/local/tmp/tb371fc-usb.XXXXXX)
log=$dir/timeline.txt
printf '%s\n' "$log"
# Ignore loss of terminal. Launch detached with nohup plus redirection for transport loss.
trap '' HUP
exec >> "$log" 2>&1
n=0
while [ "$n" -lt 90 ]; do
    read -r up idle </proc/uptime
    printf 'uptime=%s ' "$up"
    for p in sys.boot_completed sys.usb.controller sys.usb.ffs.ready sys.usb.config sys.usb.state init.svc.adbd; do
        printf '%s=%s ' "$p" "$(getprop "$p")"
    done
    for f in /sys/class/udc/a600000.*/state /sys/class/udc/a600000.*/device/power/runtime_status \
      /sys/class/backlight/*/actual_brightness /sys/power/suspend_stats/success \
      /config/usb_gadget/tb371fc-diag/UDC /config/usb_gadget/g1/UDC; do
        [ -r "$f" ] || continue
        v=
        if read -r v <"$f" 2>/dev/null; then
            printf '%s=%s ' "$f" "$v"
        fi
    done
    printf '\n'
    n=$((n+1))
    sleep 1
done
