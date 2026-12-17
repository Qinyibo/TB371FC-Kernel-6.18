#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu

dir=$(mktemp -d /data/local/tmp/tb371fc-audio.XXXXXX)
fifo=$dir/logcat
logger=

cleanup()
{
    if [ -n "$logger" ]; then
        kill "$logger" 2>/dev/null || :
    fi
    rm -f "$fifo"
    rmdir "$dir"
}
trap cleanup EXIT
mkfifo "$fifo"
printf 'probe_ready uptime='
cat /proc/uptime
logcat -v threadtime -T 1 -b system -s SystemServerTiming:D > "$fifo" &
logger=$!
exec 3< "$fifo"
marker=
while IFS= read -r record <&3; do
    case "$record" in
        *' D SystemServerTiming: StartAudioService')
            marker=$record
            break
            ;;
    esac
done
kill "$logger" 2>/dev/null || :
logger=
exec 3<&-
if [ -z "$marker" ]; then
    printf '%s\n' 'AudioService startup marker was not received' >&2
    exit 1
fi
printf '%s\n' "$marker"

system_pid=$(pidof system_server)
audio_pid=$(pidof audioserver android.hardware.audio.service || :)
for round in 1 2 3 4; do
    printf 'sample=%s uptime=' "$round"
    cat /proc/uptime
    for pid in "$system_pid" $audio_pid; do
        printf 'pid=%s ' "$pid"
        cat "/proc/$pid/comm" || :
        printf 'wchan='
        cat "/proc/$pid/wchan" || :
        printf '\nsyscall='
        cat "/proc/$pid/syscall" || :
        printf 'stack\n'
        cat "/proc/$pid/stack" || :
    done
    sleep 0.2
done
