#!/usr/bin/env bash
set -euo pipefail

adb_bin=${1:-adb}
"$adb_bin" -d shell sh -s <<'DEVICE'
set -eu

test "$(getprop sys.boot_completed)" = 1
test "$(getprop ro.boot.slot_suffix)" = _a
grep -aq 'lenovo,tb371fc' /proc/device-tree/compatible
trace="/sys/kernel/tracing/instances/tb371fc_refresh_$$"
old_min=$(settings get system min_refresh_rate)
old_peak=$(settings get system peak_refresh_rate)
restore_setting() {
    if [ "$2" = null ]; then
        settings delete system "$1" >/dev/null
    else
        settings put system "$1" "$2"
    fi
}
cleanup() {
    restore_setting min_refresh_rate "$old_min"
    restore_setting peak_refresh_rate "$old_peak"
    rmdir "$trace"
}
mkdir "$trace"
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
echo 0 > "$trace/tracing_on"
echo 1 > "$trace/events/dpu/dpu_crtc_vblank_cb/enable"
echo 1 > "$trace/events/dpu/dpu_enc_underrun_cb/enable"

uname -a
input keyevent KEYCODE_WAKEUP
for hz in 120 144 60 120 60 144 120; do
    echo "Requested ${hz}Hz"
    echo 0 > "$trace/tracing_on"
    : > "$trace/trace"
    echo 1 > "$trace/tracing_on"
    settings put system min_refresh_rate 0
    settings put system peak_refresh_rate "$hz"
    settings put system min_refresh_rate "$hz"
    sleep 2
    sf_mode=$(dumpsys SurfaceFlinger | grep -m1 'activeMode=')
    echo "$sf_mode"
    dumpsys display | grep -m1 'mActiveModeId='
    printf 'SF VSync period ns: '
    dumpsys SurfaceFlinger --latency | head -1
    echo 0 > "$trace/tracing_on"
    printf 'DPU underrun events: '
    grep -c 'dpu_enc_underrun_cb:' "$trace/trace" || [ "$?" -eq 1 ]
    : > "$trace/trace"
    echo 1 > "$trace/tracing_on"
    sleep 0.5
    echo 0 > "$trace/tracing_on"
    awk '
        /dpu_crtc_vblank_cb:/ {
            for (i = 2; i <= NF; i++)
                if ($i == "dpu_crtc_vblank_cb:") {
                    stamp = $(i - 1) + 0
                    if (++n == 1)
                        first = stamp
                    last = stamp
                    break
                }
        }
        END {
            printf "DPU vblank events: %d\n", n
            if (n > 1)
                printf "Mean DPU vblank period ns: %.0f\n", (last - first) * 1000000000 / (n - 1)
        }
    ' "$trace/trace"
    dmesg | grep 'TB371FC Tianma' | tail -1
    echo "$sf_mode" | grep -Fq "vsyncRate=$hz.00 Hz"
done

printf 'DSI/DPU errors from dmesg:\n'
dmesg | grep -Ei '(dsi|dpu).*(time.?out|underrun|fail|error)|(time.?out|underrun|fail|error).*(dsi|dpu)' || [ "$?" -eq 1 ]
DEVICE
