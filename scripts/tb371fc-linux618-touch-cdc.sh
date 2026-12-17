#!/bin/busybox sh
set -eu
bb=/bin/busybox
event=
for entry in /sys/class/input/event*; do
    [ -r "$entry/device/name" ] || continue
    read -r name < "$entry/device/name"
    [ "$name" = NVTCapacitiveTouchScreen ] || continue
    [ -z "$event" ] || { printf 'Multiple Novatek input nodes\n'; exit 1; }
    event=$entry
done
[ -n "$event" ] || { printf 'Novatek input node unavailable\n'; exit 1; }
read -r bus < "$event/device/id/bustype"
[ "$bus" = 001c ] || { printf 'Unexpected input bus %s\n' "$bus"; exit 1; }
read -r number < "$event/dev"
major=${number%:*}
minor=${number#*:}
case "$major" in ''|*[!0-9]*) exit 1 ;; esac
case "$minor" in ''|*[!0-9]*) exit 1 ;; esac
if [ "$1" = status ]; then
    printf 'Novatek input ready: %s bus=SPI dev=%s\n' "${event##*/}" "$number"
    printf 'ABS capabilities: '
    "$bb" cat "$event/device/capabilities/abs"
    exit 0
fi
[ "$1" = sample ] || exit 1
node=/dev/tb371fc-touch-evdev
sample=/dev/tb371fc-touch-sample
trap '"$bb" rm -f "$node" "$sample"' EXIT
"$bb" rm -f "$node" "$sample"
"$bb" mknod -m 0600 "$node" c "$major" "$minor"
"$bb" timeout -s KILL 12 "$bb" dd if="$node" of="$sample" bs=24 count=96 2>/dev/null || :
[ -f "$sample" ] || { printf 'Novatek input sample unavailable\n'; exit 1; }
bytes=$("$bb" wc -c < "$sample")
[ "$((bytes % 24))" -eq 0 ] && [ "$bytes" -le 2304 ] || exit 1
printf 'TB371FC TOUCH EVENTS %s\n' "$((bytes / 24))"
"$bb" base64 "$sample"
printf 'TB371FC TOUCH EVENTS END\n'
