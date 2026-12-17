#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu

default=/vendor/lib/hw/audio.primary.default.so
primary=/vendor/lib/hw/audio.primary.kona.so
default_sha=2a561fee586392372a2f3fde272cd3f4319d65e897acbd2748751b1b36807d1a
primary_sha=b4198e6752bbf94dc6aba2a851cdb2c408b6d9e0697efe98614ce168644cffd3
action=${1:-apply}

check_hash()
{
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}

[ "$(id -u)" = 0 ]
[ "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)" ]
grep -Fxq /TB371FC-LOS23/vendor-074.raw /sys/block/loop1/loop/backing_file
check_hash "$default_sha" "$default"
if [ "$action" = verify ]; then
    check_hash "$default_sha" "$primary"
    inode=$(stat -c '%i' "$primary")
    pid=$(getprop init.svc_debug_pid.vendor.audio-hal)
    [ -n "$pid" ] && [ -r "/proc/$pid/maps" ]
    awk -v inode="$inode" '$5 == inode && /audio\.primary\./ {print; found=1} END {exit !found}' "/proc/$pid/maps"
    printf 'stub_mapped=1 inode=%s hal_pid=%s uptime=' "$inode" "$pid"
    cat /proc/uptime
    for service in media.audio_flinger media.audio_policy; do service check "$service"; done
    exit 0
fi
[ "$action" = apply ]
check_hash "$primary_sha" "$primary"
for prop in ro.hardware ro.hardware.audio.primary ro.board.platform; do
    printf '%s=%s\n' "$prop" "$(getprop "$prop")"
done
ls -lZ "$default" "$primary"
old=$(getprop init.svc_debug_pid.vendor.audio-hal)
printf 'old_hal_pid=%s uptime=' "$old"
cat /proc/uptime

mount -o bind "$default" "$primary"
check_hash "$default_sha" "$primary"
# The vendor init rule restarts audioserver when the HAL restarts.
setprop ctl.restart vendor.audio-hal
