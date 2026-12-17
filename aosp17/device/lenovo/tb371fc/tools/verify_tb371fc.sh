#!/usr/bin/env bash
# Host Bash, wired root transport. Run with music playing on the built-in speakers.
set -euo pipefail
umask 077
export LC_ALL=C
stress=0
observe=0
case "$*" in
    '') ;;
    --stress) stress=1 ;;
    --observe) observe=1 ;;
    *) echo 'Usage: verify_tb371fc.sh [--stress|--observe]' >&2; exit 2 ;;
esac
serial=${ANDROID_SERIAL:-<DEVICE-SERIAL>}
bridge=${ADB:-adb}
log=$(mktemp -d "$PWD/tb371fc-check.XXXXXXXX")
echo "Evidence: $log"
failures=0
backlight=/sys/class/backlight/panel0-backlight
original_brightness=
rotation=
restore_radio=0
restore_screen=0

device() {
    timeout 30 "$bridge" -s "$serial" shell -T "$@" | sed 's/\r$//'
}

record() {
    printf '%s\n' "$*" | tee -a "$log/results.txt"
}

fail() {
    failures=$((failures + 1))
    record "FAIL $*"
}

# A transport or read error must never count as an empty result.
match() {
    local rc
    if grep -Eq -- "$2" "$log/$1"; then
        record "PASS $3"
    else
        rc=$?
        if ((rc != 1)); then exit "$rc"; fi
        fail "$3 (see $1)"
    fi
}

reject() {
    local rc
    if grep -Eq -- "$2" "$log/$1"; then
        fail "$3 (see $1)"
    else
        rc=$?
        if ((rc != 1)); then exit "$rc"; fi
        record "PASS $3"
    fi
}

restore() {
    local rc=$?
    trap - EXIT
    if [[ -n "$original_brightness" ]]; then
        device "echo $original_brightness > $backlight/brightness" || rc=1
    fi
    if ((restore_screen)); then device input keyevent KEYCODE_WAKEUP || rc=1; fi
    if ((restore_radio)); then
        device cmd wifi set-wifi-enabled enabled || rc=1
        device svc bluetooth enable || rc=1
    fi
    case "$rotation" in
        free) device wm user-rotation free || rc=1 ;;
        lock*) device wm user-rotation lock "${rotation##* }" || rc=1 ;;
    esac
    exit "$rc"
}

[[ $(device id -u) == 0 && $(device getprop sys.boot_completed) == 1 ]] ||
    { echo 'Requires a fully booted root shell.' >&2; exit 2; }
product=$(device getprop ro.product.device)
[[ $(device getprop ro.serialno) == "$serial" && "${product,,}" == tb371fc ]] ||
    { echo 'Unexpected serial or product.' >&2; exit 2; }
trap restore EXIT
trap 'exit 130' INT TERM HUP

tombstones() {
    device 'find /data/tombstones -type f -exec stat -c "%n %i %s %y" {} +' | sort
}

start_fault_window() {
    boot=$(device cat /proc/sys/kernel/random/boot_id)
    stamp=$(device date +%s.%6N)
    [[ -n "$boot" && "$stamp" =~ ^[0-9]+\.[0-9]{6}$ ]] || exit 2
    tombstones > "$log/initial.tombstones"
    device dmesg > "$log/initial.dmesg"
    [[ -s "$log/initial.dmesg" ]] || exit 2
}

finish_fault_window() {
    [[ $(device cat /proc/sys/kernel/random/boot_id) == "$boot" ]] ||
        { echo "Boot changed during fault window" >&2; exit 1; }
    tombstones > "$log/final.tombstones"
    comm -13 "$log/initial.tombstones" "$log/final.tombstones" > "$log/new.tombstones"
    device logcat -d -b crash -T "$stamp" -v epoch -v usec > "$log/new.crash"
    device dmesg > "$log/final.dmesg"
    # Reject an overrun instead of treating a truncated ring as clean.
    local n
    n=$(wc -l < "$log/initial.dmesg")
    if head -n "$n" "$log/final.dmesg" | cmp "$log/initial.dmesg" -; then
        tail -n "+$((n+1))" "$log/final.dmesg" > "$log/new.dmesg"
        reject new.dmesg 'Call [Tt]race:|BUG[: ]|exited with status [1-9]|Kernel panic|watchdog:.*lockup' 'no new kernel or init errors'
    else
        fail 'kernel ring changed or wrapped'
    fi
    reject new.tombstones '[^[:space:]]' 'no new or replaced tombstones'
    reject new.crash '[^[:space:]]' 'no new crash records'
}

record 'L1: system integrity'
start_fault_window
device cat /proc/1/mountinfo > "$log/mounts"
reject mounts '/postinstall([/ ,]|$)|tb371fc-vendor-loop| /vendor .* - overlay ' 'physical vendor'
match mounts ' /vendor .* - erofs /dev/block/' 'vendor EROFS'
device 'ls -laZR /vendor /system /product /system_ext /odm' > "$log/contexts"
reject contexts '[: ]unlabeled:' 'SELinux image labels'
device 'getprop | grep -F "[init.svc."' > "$log/props"
reject props '\[init\.svc\.(vendor\.)?(per_mgr|per_proxy|wifidisplayhalservice|perf-hal-2-2|qteeconnector[^]]*|wfdvndservice|hwdiag)\]' 'retired service declarations'
reject props '\[init\.svc\.vendor\.cpustatsd\]' 'vendor CPU stats retired'
# A17 libpsi opens one writable memory trigger per pressure level.
# The read-only pressure counter is not a registered trigger.
device 'set -eu
pid=$(pidof lmkd)
cd "/proc/$pid"
echo "lmkd $pid"
fds=$(ls -l fd)
echo "$fds" | grep -F " -> /proc/pressure/memory"
for fd in $(echo "$fds" | sed -nE "s/^.* ([0-9]+) -> anon_inode:\[eventpoll\]$/\1/p"); do
    sed -nE "s/^tfd: +([0-9]+) events: +([0-9a-f]+) .*/watch \1 \2/p" "fdinfo/$fd"
done
test "$pid" = "$(pidof lmkd)"' > "$log/psi"
if awk '
    /^l.w/ && $NF == "/proc/pressure/memory" { trigger[$(NF-2)] = 1 }
    $1 == "watch" && $3 ~ /[2367abef]$/ && ($2 in trigger) { active[$2] = 1 }
    END { for (fd in active) count++; exit (count != 2) }
' "$log/psi"; then
    record 'PASS two LMKD memory PSI triggers registered for EPOLLPRI'
else
    fail 'LMKD memory PSI triggers missing (see psi)'
fi

if ANDROID_SERIAL="$serial" ADB="$bridge" bash "$(dirname "$0")/verify-cpustats.sh" \
        "${CPU_STATS_PROBE:?build cpustats-progress.c for Android arm64}" > "$log/cpustats" 2>&1; then
    record 'PASS stable AOSP cpustatsd and 8 active ring buffers'
else
    fail 'native CPU statistics unavailable (see cpustats)'
fi

# No screen, radio or persistent setting changes in this mode.
# The CPU probe only uses a temporary directory under /dev.
if ((observe)); then
    device cat /sys/kernel/debug/wakeup_sources > "$log/wakeup_sources"
    device cat /sys/power/suspend_stats/success /sys/power/suspend_stats/fail > "$log/suspend"
    finish_fault_window
    record "Observation failures: $failures"
    exit "$((failures != 0))"
fi

record 'L2: hardware'
device 'dumpsys media.audio_flinger' > "$log/flinger"
if ! device 'cat /proc/asound/cards /proc/asound/pcm' > "$log/alsa"; then
    fail 'cannot read ALSA cards'
fi
match alsa 'TB371FCFirstTFA' 'QS sound card'
match alsa 'MultiMedia2.*capture 1' 'WCD capture endpoint'
if ! device 'cat /proc/asound/card0/pcm0p/sub0/status /proc/asound/card0/pcm0p/sub0/hw_params' > "$log/pcm"; then
    fail 'cannot read PCM status'
fi
match pcm 'state: RUNNING' 'physical PCM running'
match pcm '^channels: 4$' 'four TDM slots'
device 'ps -A -o ARGS' > "$log/services"
match services '/android\.hardware\.audio\.service-aidl\.tb371fc([[:space:]]|$)' 'board audio HAL'
reject services '/android\.hardware\.audio\.service-aidl\.example([[:space:]]|$)' 'old core HAL absent'
awk '/^(Output|Input) thread / {out=($1=="Output"); playing=0; speaker=0}
     out && /Standby: no/ {playing=1}
     out && /Output devices:.*SPEAKER/ {speaker=1}
     out && playing && speaker {print; out=0}' "$log/flinger" > "$log/active-speaker"
match active-speaker '[^[:space:]]' 'active speaker on same output thread'

device dumpsys sensorservice > "$log/sensors"
match sensors 'Total 41 h/w sensors,' '41 hardware sensors'
device dumpsys bluetooth_manager > "$log/bt"
match bt '^[[:space:]]*[Ss]tate:[[:space:]]+(STATE_)?ON[[:space:]]*$' 'Bluetooth ON'
if ! device 'for n in /sys/class/video4linux/video*/name; do
    p=${n%/name}; node=/dev/${p##*/}
    test -c "$node" || exit 1
    printf "%s " "$node"
    cat "$n" || exit 1
done' > "$log/video"; then fail 'cannot enumerate V4L2 devices'; fi
match video '^/dev/video[0-9]+ qcom-venus-decoder' 'Venus decoder character device'
# This board exposes ONLINE through the observer, VBUS through ADC5,
# and net cell current through MM8013. None measures USB input amperage.
device 'cat /sys/class/power_supply/pm8150b-usb-observed/uevent /sys/class/power_supply/mm8013/uevent' > "$log/power"
device 'set -eu
cat /sys/class/power_supply/pm8150b-usb-observed/online
set -- /sys/bus/iio/devices/iio:device*/in_voltage_usb_in_v_16_label
test "$#" = 1
test "$(cat "$1")" = usb_in_v_16
cat "${1%_label}_input"' > "$log/input"
device 'cd /sys/class/power_supply/mm8013 && cat status current_now' > "$log/battery"
mapfile -t input < "$log/input"
[[ ${#input[@]} == 2 && ${input[0]} =~ ^[01]$ && ${input[1]} =~ ^[0-9]+$ ]] || exit 2
record "USB online=${input[0]} VBUS uV=${input[1]}"
if [[ ${input[0]} != 1 ]] || ((input[1] == 0)); then fail 'no live USB supply'; fi
match battery '^Charging$' 'battery charging status'
# The 6.18.65 gauge reports positive discharge. Normalize to current into the cell.
raw=$(tail -n 1 "$log/battery")
[[ "$raw" =~ ^-?[0-9]+$ ]] || exit 2
record "Net battery charge uA=$((-raw))"
if ((raw >= 0)); then fail 'battery has no net gain'; fi

original_brightness=$(device cat "$backlight/brightness")
[[ "$original_brightness" =~ ^[0-9]+$ ]] || exit 2
for level in 0 20 240; do
    device "echo $level > $backlight/brightness"
    actual=$(device cat "$backlight/actual_brightness")
    record "KTZ requested=$level actual=$actual"
    if [[ "$actual" != "$level" ]]; then fail "brightness $level"; fi
done
device "echo $original_brightness > $backlight/brightness"
original_brightness=

check_network() {
    local phase=$1
    device cmd wifi status > "$log/$phase.wifi"
    match "$phase.wifi" 'Wifi is connected|WifiInfo:.*COMPLETED' "Wi-Fi associated $phase"
    if ! device ip -4 route get 223.5.5.5 > "$log/$phase.route"; then
        fail "no IPv4 route $phase"
    fi
    match "$phase.route" 'dev wlan0( |$)' "Wi-Fi route $phase"
    if device 'printf "GET / HTTP/1.0\r\nHost: www.baidu.com\r\nConnection: close\r\n\r\n" | toybox nc -w 5 www.baidu.com 80' > "$log/$phase.http"; then
        head -n 1 "$log/$phase.http" > "$log/$phase.status"
        match "$phase.status" '^HTTP/1\.[01] 200( |$)' "HTTP 200 $phase"
    else
        fail "HTTP transport $phase"
    fi
}
check_network initial

wait_state() {
    local query=$1 pattern=$2 deadline=$((SECONDS + 25)) rc
    while ((SECONDS < deadline)); do
        device "$query" > "$log/transition"
        if grep -Eq "$pattern" "$log/transition"; then return 0; else rc=$?; fi
        if ((rc != 1)); then exit "$rc"; fi
    done
    fail "timeout: $query -> $pattern"
    exit 1
}

health() {
    local label=$1 current free_kib
    current=$(device 'pidof system_server && pidof surfaceflinger && pidof audioserver')
    if [[ "$current" != "$baseline" ]]; then fail "service restart $label"; fi
    device 'cat /proc/meminfo /proc/pressure/memory /sys/fs/cgroup/apps/memory.events' > "$log/$label.memory"
    free_kib=$(awk '/^MemAvailable:/ {print $2}' "$log/$label.memory")
    record "$label MemAvailable_kB=$free_kib"
    printf '%s\n' "$current" > "$log/$label.pids"
    if [[ ! "$free_kib" =~ ^[0-9]+$ ]] || ((free_kib < 524288)); then fail "memory pressure $label"; fi
    awk '$1=="oom_kill" {print $2}' "$log/$label.memory" > "$log/$label.oom"
    [[ -s "$log/$label.oom" ]] || exit 1
    if [[ "$label" != baseline ]] && ! cmp "$log/baseline.oom" "$log/$label.oom"; then
        fail "new app OOM kill $label"
    fi
}

if ((stress)); then
    record 'L3: state transitions'
    [[ "$serial" =~ ^[a-zA-Z0-9]+$ ]] || { echo 'Use wired USB for radio stress.' >&2; exit 2; }
    grep -q '^Wifi is connected' "$log/initial.wifi" || exit 2
    grep -Eq '^[[:space:]]*[Ss]tate:[[:space:]]+(STATE_)?ON[[:space:]]*$' "$log/bt" || exit 2
    wait_state 'dumpsys power' 'mWakefulness=Awake'
    baseline=$(device 'pidof system_server && pidof surfaceflinger && pidof audioserver')
    health baseline
    record "Baseline service PIDs: $baseline"
    counter=/sys/power/suspend_stats/success
    for ((i=1; i<=20; i++)); do
        before=$(device cat "$counter")
        restore_screen=1
        device input keyevent KEYCODE_SLEEP
        wait_state 'dumpsys power' 'mWakefulness=Asleep'
        after=$before
        deadline=$((SECONDS + 12))
        while ((SECONDS < deadline)); do
            after=$(device cat "$counter")
            if ((after > before)); then break; fi
        done
        if ((after <= before)); then fail "no kernel suspend during cycle-$i"; fi
        device input keyevent KEYCODE_WAKEUP
        wait_state 'dumpsys power' 'mWakefulness=Awake'
        restore_screen=0
        record "suspend-$i counter $before -> $after"
        health "wake-$i"
    done
    rotation=$(device wm user-rotation)
    [[ "$rotation" =~ ^(free|lock\ [0-3])$ ]] || exit 2
    for ((i=1; i<=20; i++)); do
        for position in 1 0; do
            device wm user-rotation lock "$position"
            wait_state 'dumpsys window displays' "mRotation=$position mDeferredRotationPauseCount=0"
        done
        health "rotation-$i"
    done
    restore_radio=1
    for ((i=1; i<=10; i++)); do
        device cmd wifi set-wifi-enabled disabled
        wait_state 'cmd wifi status' '^Wifi is disabled'
        device svc bluetooth disable
        wait_state 'dumpsys bluetooth_manager' '^[[:space:]]*[Ss]tate:[[:space:]]+(STATE_)?OFF[[:space:]]*$'
        device cmd wifi set-wifi-enabled enabled
        wait_state 'cmd wifi status' '^Wifi is connected'
        wait_state 'ip -4 addr show wlan0' 'inet [0-9]'
        device svc bluetooth enable
        wait_state 'dumpsys bluetooth_manager' '^[[:space:]]*[Ss]tate:[[:space:]]+(STATE_)?ON[[:space:]]*$'
        health "radios-$i"
    done
    restore_radio=0
    check_network reconnected
fi

record 'L4: rendering, clocks and memory'
device 'getprop | grep -E "^\\[(mmd\\.|ro\\.lmk\\.|ro\\.build\\.characteristics)"' > "$log/tuning"
device 'cat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control' > "$log/controllers"
match controllers '(^| )memory( |$)' 'memory controller'
match tuning '^\[ro\.build\.characteristics\]: \[tablet\]$' 'tablet product'
match tuning '^\[mmd\.setup_complete\]: \[true\]$' 'mmd setup'
device dumpsys SurfaceFlinger > "$log/sf"
match sf 'GLES:.*(Adreno|FD650|fd650|freedreno|Turnip)' 'Adreno hardware renderer'
reject sf 'GLES:.*(SwiftShader|llvmpipe|softpipe)' 'software renderer absent'
device dumpsys display > "$log/display"
match display 'mActiveSfDisplayMode=.*peakRefreshRate=14(3\.[5-9][0-9]*|4(\.[0-4][0-9]*)?)([^0-9.]|$)' 'active 144 Hz mode'
if ! device 'for p in /sys/devices/system/cpu/cpufreq/policy*; do
    printf "%s kHz " "$p"; cat "$p/scaling_cur_freq" || exit 1
done
for p in /sys/class/devfreq/*; do
    readlink -f "$p" || exit 1
    printf "%s Hz " "$p"; cat "$p/cur_freq" || exit 1
done' > "$log/frequencies"; then fail 'frequency sampling failed'; fi
match frequencies 'policy[0-9]+ kHz [1-9]' 'CPU frequencies'
match frequencies '(gpu|kgsl)[^ ]* Hz [0-9]+' 'GPU devfreq'
match frequencies '(ufshc|ufs)[^ ]* Hz [0-9]+' 'UFS devfreq'
device 'cat /proc/self/cgroup /proc/swaps /proc/pressure/memory /proc/meminfo' > "$log/memory"
match memory '^0::/' 'cgroup v2'
match memory 'zram0[[:space:]]+partition[[:space:]]+[1-9]' 'active zram swap'
device cat /sys/kernel/mm/transparent_hugepage/shmem_enabled > "$log/shmem-policy"
match shmem-policy '\[within_size\]' 'size-bounded shmem hugepages'
device 'cd /sys/fs/cgroup/apps && cat memory.high memory.swap.high memory.current memory.swap.current memory.events' > "$log/limits"
if [[ $(sed -n '1p' "$log/limits") != 5905580032 || $(sed -n '2p' "$log/limits") != 3221225472 ]]; then
    fail 'apps memory.high or memory.swap.high'
fi
device 'cd /sys/block/zram0 && cat disksize comp_algorithm mm_stat' > "$log/zram"
match zram '\[lz4\]' 'active zram compressor'
match props '^\[init\.svc\.audioserver\]: \[running\]' 'audioserver running'
finish_fault_window
record "Failures: $failures"
((failures == 0))
