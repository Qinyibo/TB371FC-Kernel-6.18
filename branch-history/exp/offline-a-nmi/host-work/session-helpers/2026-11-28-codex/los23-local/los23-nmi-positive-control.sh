#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
#
# TB371FC pseudo-NMI positive control (T1 / T2 / T3).
#
# WHAT THIS PROVES
#   Counter activity alone (test-016/019) only proves "a PMU overflow IRQ
#   arrives on an idle CPU".  arch/arm64/kernel/watchdog_hld.c:30-40 says the
#   perf hardlockup detector still initialises successfully when pseudo-NMI is
#   off, in which case it can never see a CPU with IRQs masked and is simply
#   broken.  This script drives a controlled, IRQ-masked window on one CPU and
#   judges the result from the kernel log, not from counters.
#
#   T1  capability snapshot (cmdline, sysctls, PMU NMI advertisement, IRQ deltas)
#   T2  disable_irq window with the detector armed  -> must report a hardlockup
#   T3  same window with the detector disabled      -> must NOT report one,
#       and must have actually run.  Both T2 and T3 take part in the verdict:
#       T2 report + T3 executed + T3 silent is the only path to exit 0.
#
# WHERE TO RUN
#   TB371FC initramfs, after the second-stage kernel is up and before Android
#   init takes the console.  At that point the Android-stage cmdline applies,
#   which carries panic=10: a hardlockup panic would reboot the device 10 s
#   later and destroy the evidence, hence the hardlockup_panic guard below.
#
# HOW SUCCESS IS JUDGED  (never by the insmod exit status)
#   The module runs the lockup synchronously from module_init() and ALWAYS
#   returns -EAGAIN on the normal path (lib/test_lockup.c:614), so insmod exits
#   non-zero even on a perfect run.  Execution is therefore proven only by the
#   module's own kernel log lines:
#       test_lockup: START pid=... disable_irq ...
#       test_lockup: Start on CPU<n>
#       test_lockup: Finish on CPU<n> in <ns> ns
#       test_lockup: FINISH in <ns> ns
#   and the detector's own report, which in 6.18.64 is exactly
#       "CPU<u>: Watchdog detected hard LOCKUP on cpu <u>"      (kernel/watchdog.c:221)
#   A bare "NMI backtrace for cpu N" is NOT a hardlockup report and is never
#   accepted as one: those lines also appear for an unrelated backtrace request.
#
# TIMING (measured, not assumed)
#   The authoritative duration is the FINISH line's nanosecond count; the
#   script also measures the uptime delta across insmod.  The window is 12 s on
#   purpose: arm64 flags a hardlockup once the per-CPU hrtimer count has been
#   frozen across two checks, i.e. ~2 * watchdog_thresh = 8 s at thresh=4, so
#   12 s leaves a 50% margin.  Do not shorten it to make the boot faster.
#
# SAFETY vs THE HARDWARE WATCHDOG (30 s bite on this platform)
#   * one IRQ-off window is 12 s, i.e. half the hard timeout; the 20 s gap
#     between T2 and T3 guarantees two 10 s ping periods in which the watchdog
#     is fed normally, so a delayed ping never accumulates into a bite;
#   * the remaining-time margin is checked BEFORE any IRQ-off window
#     (W0/W1 below).  /sys/class/watchdog/watchdog0/timeleft is preferred, but
#     qcom_wdt registers no get_timeleft op (drivers/watchdog/qcom-wdt.c:156)
#     so on this platform that attribute does not exist.  In that case the
#     margin is measured from the watchdog_ping tracepoint instead (last ping
#     age + window + margin <= timeout).  If neither source is available the
#     script refuses: an unknown margin is never treated as a safe one.
#   * the ping feed during the window is counted and reported; if it cannot be
#     verified the script stops BEFORE T3 and never claims success.
#   * expected wall time: up to ~90 s (6 s T1 + up to 25 s ping baseline +
#     12 s window + 2 s settle + up to 8 s report wait + 20 s gap + 12 s window).
#
# USAGE
#   los23-nmi-positive-control.sh [MODULE_PATH]
#
# EXIT CODES
#   0 = verified: T2 reported a hardlockup, T3 ran and stayed silent
#   2 = precondition refused (nothing was executed)
#   3 = T2 ran but produced no hardlockup report
#   4 = T2 hard failure (module/symbols, not executed, CPU not watched, arming failed)
#   5 = T3 control failure (cannot disable, not executed, or it reported)
#   6 = watchdog ping feed unverified: T3 was NOT attempted
#
# HOST-SIDE SIMULATION
#   Set TB371FC_NMI_ROOT to a fake tree root to redirect every /proc and /sys
#   access there.  Used by los23-nmi-positive-control-test.sh; unset on device.
set -u

R=${TB371FC_NMI_ROOT:-}

UPTIME=$R/proc/uptime
CMDLINE=$R/proc/cmdline
IRQS=$R/proc/interrupts
ONLINE=$R/sys/devices/system/cpu/online
NMI_WD=$R/proc/sys/kernel/nmi_watchdog
THRESH=$R/proc/sys/kernel/watchdog_thresh
CPUMASK=$R/proc/sys/kernel/watchdog_cpumask
HL_PANIC=$R/proc/sys/kernel/hardlockup_panic
HL_ALL_BT=$R/proc/sys/kernel/hardlockup_all_cpu_backtrace
KMSG=$R/dev/kmsg
TRACE=$R/sys/kernel/tracing
WD=$R/sys/class/watchdog/watchdog0

WINDOW_S=12          # IRQ-off window per stage; >= 2 * watchdog_thresh + 50%
SETTLE_S=2           # after insmod returns, before judging the log
GAP_S=20             # between T2 and T3 (>= two 10 s watchdog ping periods)
REPORT_WAIT_S=8      # extra wall clock tolerated before declaring "no report"
PING_WAIT_S=25       # baseline wait for one watchdog_ping event (> 2 periods)
MARGIN_S=3           # residual margin demanded on top of the window

# Only the detector's own line counts.  'NMI backtrace for cpu' deliberately
# left out: it is emitted for any backtrace request and proves nothing.
hard_re='Watchdog detected hard ?LOCKUP'
soft_re='soft ?LOCKUP|softlockup'

module=${1:-/lib/modules/$(uname -r)/test_lockup.ko}

saved_nmi_wd=
saved_hl_bt=
trace_on=0
trace_dir=
feed_path=

# ------------------------------------------------------------------ utilities
marker() {
    printf '<6>%s\n' "$*" > "$KMSG" 2>/dev/null || :
    printf '%s\n' "$*"
}

kv() {
    [ -r "$1" ] || return 0
    read -r v _ < "$1" 2>/dev/null || return 0
    printf '%s' "$v"
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
    esac
    return 0
}

uptime_ms() {
    [ -r "$UPTIME" ] || { echo 0; return; }
    read -r u _ < "$UPTIME" 2>/dev/null || { echo 0; return; }
    s=${u%%.*}
    f=${u#*.}
    [ "$f" = "$u" ] && f=00
    f=$(printf '%s' "$f" | cut -c1-2)
    while [ "${#f}" -lt 2 ]; do f="${f}0"; done
    f=${f#0}
    [ -z "$f" ] && f=0
    case "$s$f" in
        *[!0-9]*) echo 0 ;;
        *) echo $(( s * 1000 + f * 10 )) ;;
    esac
}

log_lines() {
    dmesg 2>/dev/null | wc -l | tr -d ' '
}

log_since() {
    dmesg 2>/dev/null | tail -n "+$(( $1 + 1 ))"
}

pmu_counters() {
    grep -i 'arm-pmu' "$IRQS" 2>/dev/null || :
}

# cpumask_has_cpu MASK CPU -> 0 yes, 1 no, 2 unparsable (fail closed)
cpumask_has_cpu() {
    m=$1
    c=$2
    is_uint "$c" || return 2
    case "$m" in
        '') return 2 ;;
    esac
    case "$m" in
        *[!0-9a-fA-F,-]*) return 2 ;;
    esac
    case "$m" in
        *[a-fA-F]*)
            # hexadecimal bitmask
            i=1
            n=${#m}
            val=0
            while [ "$i" -le "$n" ]; do
                d=$(printf '%s' "$m" | cut -c"$i")
                case "$d" in
                    [0-9]) d=$(( d )) ;;
                    a|A) d=10 ;; b|B) d=11 ;; c|C) d=12 ;;
                    d|D) d=13 ;; e|E) d=14 ;; f|F) d=15 ;;
                    *) return 2 ;;
                esac
                val=$(( val * 16 + d ))
                i=$(( i + 1 ))
            done
            p=1
            j=0
            while [ "$j" -lt "$c" ]; do p=$(( p * 2 )); j=$(( j + 1 )); done
            [ $(( (val / p) % 2 )) = 1 ]
            return
            ;;
    esac
    # range/list form, as printed by /proc/sys/kernel/watchdog_cpumask
    old_ifs=$IFS
    IFS=,
    rc=1
    for part in $m; do
        case "$part" in
            *-*)
                lo=${part%-*}
                hi=${part#*-}
                if is_uint "$lo" && is_uint "$hi"; then
                    if [ "$lo" -le "$c" ] && [ "$c" -le "$hi" ]; then rc=0; break; fi
                else
                    rc=2; break
                fi
                ;;
            *)
                if is_uint "$part"; then
                    if [ "$part" = "$c" ]; then rc=0; break; fi
                else
                    rc=2; break
                fi
                ;;
        esac
    done
    IFS=$old_ifs
    return "$rc"
}

cleanup() {
    if [ -n "$saved_hl_bt" ]; then
        printf '%s\n' "$saved_hl_bt" > "$HL_ALL_BT" 2>/dev/null || :
    fi
    if [ "$trace_on" = 1 ] && [ -n "$trace_dir" ]; then
        printf '0\n' > "$trace_dir/events/ipi/ipi_entry/enable" 2>/dev/null || :
        printf '0\n' > "$trace_dir/events/watchdog/enable" 2>/dev/null || :
        printf '0\n' > "$trace_dir/tracing_on" 2>/dev/null || :
    fi
    if [ -n "$saved_nmi_wd" ]; then
        if [ "$(kv "$NMI_WD")" != "$saved_nmi_wd" ]; then
            printf '%s\n' "$saved_nmi_wd" > "$NMI_WD" 2>/dev/null || :
            marker "TB371FC_NMI_CLEANUP nmiwatchdog_restored=$saved_nmi_wd"
        fi
    fi
    rmmod test_lockup >/dev/null 2>&1 || :
}
trap cleanup 0 1 2 15

# -------------------------------------------------------------- preconditions
[ "$(id -u)" = 0 ] || { printf '%s\n' 'need root' >&2; exit 2; }

[ -n "$R" ] && marker "TB371FC_NMI_SIMULATED root=$R"

up=$(kv "$UPTIME")
case "$up" in
    ''|*[!0-9.]*) marker "TB371FC_NMI_SKIPPED reason=unreadable_uptime"; exit 2 ;;
esac
if [ "${up%%.*}" -gt 180 ]; then
    marker "TB371FC_NMI_SKIPPED reason=too_late uptime=$up"
    exit 2
fi

# Every safety input is read-only here and fails closed when unreadable.
thresh=$(kv "$THRESH")
is_uint "$thresh" || { marker 'TB371FC_NMI_SKIPPED reason=unreadable_watchdog_thresh'; exit 2; }
if [ $(( thresh * 2 )) -gt "$WINDOW_S" ]; then
    marker "TB371FC_NMI_SKIPPED reason=window_too_short window=${WINDOW_S}s need=$(( thresh * 2 ))s"
    exit 2
fi

hlp=$(kv "$HL_PANIC")
is_uint "$hlp" || { marker 'TB371FC_NMI_SKIPPED reason=hardlockup_panic_unreadable'; exit 2; }
if [ "$hlp" != 0 ]; then
    marker "TB371FC_NMI_SKIPPED reason=hardlockup_panic_enabled value=$hlp"
    exit 2
fi

[ -s "$module" ] || { marker "TB371FC_NMI_SKIPPED reason=no_module path=$module"; exit 2; }

running=$(uname -r)
vm=
if command -v modinfo >/dev/null 2>&1; then
    vm=$(modinfo -F vermagic "$module" 2>/dev/null | cut -d' ' -f1)
fi
if [ -z "$vm" ]; then
    vm=$(grep -ao 'vermagic=[^ ]*' "$module" 2>/dev/null | head -1 | cut -d= -f2)
fi
if [ -n "$vm" ] && [ "$vm" != "$running" ]; then
    marker "TB371FC_NMI_ABORT reason=vermagic module=$vm kernel=$running"
    exit 4
fi
marker "TB371FC_NMI_MODULE path=$module vermagic=${vm:-unknown} kernel=$running"

# ------------------------------------------------------- W0 watchdog safety gate
wd_state=$(kv "$WD/state")
wd_timeout=$(kv "$WD/timeout")
wd_timeleft=$(kv "$WD/timeleft")

[ "$wd_state" = active ] || {
    marker "TB371FC_NMI_SKIPPED reason=watchdog_not_active state=${wd_state:-unreadable}"
    exit 2
}
is_uint "$wd_timeout" || { marker 'TB371FC_NMI_SKIPPED reason=watchdog_timeout_unreadable'; exit 2; }
if [ "$wd_timeout" -lt $(( WINDOW_S * 2 )) ]; then
    marker "TB371FC_NMI_SKIPPED reason=watchdog_timeout_too_short timeout=${wd_timeout}s window=${WINDOW_S}s"
    exit 2
fi

timeleft_src=none
if is_uint "$wd_timeleft"; then
    if [ "$wd_timeleft" -lt $(( WINDOW_S + MARGIN_S )) ]; then
        marker "TB371FC_NMI_SKIPPED reason=watchdog_timeleft_low timeleft=${wd_timeleft}s need=$(( WINDOW_S + MARGIN_S ))s"
        exit 2
    fi
    timeleft_src=sysfs
else
    # qcom_wdt has no get_timeleft op, so the attribute is absent here.  The
    # margin is then measured from the ping tracepoint (W1); until that proof
    # exists no IRQ-off window may run.
    timeleft_src=absent
fi
marker "TB371FC_NMI_WDOG state=$wd_state timeout=${wd_timeout}s timeleft=${wd_timeleft:-absent} source=$timeleft_src window=${WINDOW_S}s gap=${GAP_S}s"

saved_nmi_wd=$(kv "$NMI_WD")
is_uint "$saved_nmi_wd" || { marker 'TB371FC_NMI_SKIPPED reason=nmi_watchdog_unreadable'; exit 2; }
saved_hl_bt=$(kv "$HL_ALL_BT")
marker "TB371FC_NMI_SAVED nmi_watchdog=$saved_nmi_wd hardlockup_all_cpu_backtrace=${saved_hl_bt:-none}"

# ------------------------------------------- W1 ping baseline (trace instance)
if [ ! -e "$TRACE/events/watchdog/enable" ] && command -v mount >/dev/null 2>&1; then
    mkdir -p "$TRACE" 2>/dev/null || :
    mount -t tracefs tracefs "$TRACE" 2>/dev/null || :
fi
if [ -e "$TRACE/events/watchdog/enable" ]; then
    mkdir "$TRACE/instances/tb371fc-nmi" 2>/dev/null || :
    if [ -d "$TRACE/instances/tb371fc-nmi" ]; then
        ni=$TRACE/instances/tb371fc-nmi
        printf '64\n' > "$ni/buffer_size_kb" 2>/dev/null || :
        printf '1\n' > "$ni/events/watchdog/enable" 2>/dev/null || :
        printf '1\n' > "$ni/events/ipi/ipi_entry/enable" 2>/dev/null || :
        printf '1\n' > "$ni/tracing_on" 2>/dev/null || :
        trace_on=1
        trace_dir=$ni
        feed_path=$ni/trace
    fi
fi

ping_baseline=absent
if [ -n "$feed_path" ]; then
    waited=0
    while [ "$waited" -lt "$PING_WAIT_S" ]; do
        if [ -r "$feed_path" ] && grep -q 'watchdog_ping' "$feed_path" 2>/dev/null; then
            last_ping=$(sed -n 's/.*[[:space:]]\([0-9][0-9]*\)\.\([0-9][0-9]*\): watchdog_ping.*/\1/p' "$feed_path" 2>/dev/null | tail -1)
            [ -n "$last_ping" ] && ping_baseline=$last_ping
            break
        fi
        sleep 5
        waited=$(( waited + 5 ))
    done
fi

now_s=$(($(uptime_ms) / 1000))
if [ "$ping_baseline" != absent ] && is_uint "$ping_baseline"; then
    age=$(( now_s - ping_baseline ))
    [ "$age" -lt 0 ] && age=0
    margin=$(( wd_timeout - age - WINDOW_S - MARGIN_S ))
    marker "TB371FC_NMI_PING_SOURCE last_ping=${ping_baseline}s age=${age}s margin=${margin}s"
    if [ "$margin" -lt 0 ] && [ "$timeleft_src" != sysfs ]; then
        marker "TB371FC_NMI_SKIPPED reason=ping_margin_negative age=${age}s timeout=${wd_timeout}s"
        exit 2
    fi
else
    marker "TB371FC_NMI_PING_SOURCE last_ping=absent"
    if [ "$timeleft_src" != sysfs ]; then
        # no timeleft and no observed ping: the margin is unknown, refuse.
        marker 'TB371FC_NMI_SKIPPED reason=no_margin_evidence'
        exit 2
    fi
fi

# ------------------------------------------------------------------------- T1
marker "TB371FC_NMI_T1_BEGIN uptime=$up"
printf 'online_cpus=%s\n' "$(kv "$ONLINE")"
printf 'nmi_watchdog=%s\n' "$saved_nmi_wd"
printf 'watchdog_thresh=%s\n' "$thresh"
printf 'watchdog_cpumask=%s\n' "$(kv "$CPUMASK")"
cat "$CMDLINE" 2>/dev/null || :

if dmesg 2>/dev/null | grep -q 'hw perfevents:.*using NMIs'; then
    marker "TB371FC_NMI_T1_PMU_NMI=present"
else
    marker "TB371FC_NMI_T1_PMU_NMI=absent line=$(dmesg 2>/dev/null | grep 'hw perfevents:' | tail -1)"
fi

printf '%s\n' 'TB371FC_NMI_T1_IRQ_BEFORE'
pmu_counters
sleep 6
printf '%s\n' 'TB371FC_NMI_T1_IRQ_AFTER'
pmu_counters

# ------------------------------------------------------------------------- T2
idx=$(log_lines)

printf '1\n' > "$NMI_WD" 2>/dev/null || :
armed=$(kv "$NMI_WD")
if [ "$armed" != 1 ]; then
    marker "TB371FC_NMI_T2_ARM_FAILED readback=${armed:-unreadable}"
    exit 4
fi
marker "TB371FC_NMI_T2_BEGIN uptime=$(kv "$UPTIME") thresh=$thresh window=${WINDOW_S}s nmi_watchdog=$armed"

t2_start=$(uptime_ms)
# There is no "test_lockup=1" parameter in 6.18; all_cpus=0 keeps the lockup
# synchronous inside module_init(), so insmod returns only after FINISH.
insmod_out=$(insmod "$module" disable_irq=1 time_secs="$WINDOW_S" iterations=1 all_cpus=0 2>&1)
insmod_rc=$?
t2_end=$(uptime_ms)
sleep "$SETTLE_S"

slice=$(log_since "$idx")
started=$(printf '%s\n' "$slice" | grep -c 'test_lockup: START pid=')
finished_cpu=$(printf '%s\n' "$slice" | grep -c 'test_lockup: Finish on CPU')
finish_ns=$(printf '%s\n' "$slice" | sed -n 's/.*test_lockup: FINISH in \([0-9][0-9]*\) ns.*/\1/p' | head -1)
finish_overall=$(printf '%s\n' "$slice" | grep -c 'test_lockup: FINISH in ')
test_cpu=$(printf '%s\n' "$slice" | sed -n 's/.*test_lockup: Start on CPU\([0-9][0-9]*\).*/\1/p' | head -1)

insmod_class=other_nonzero
if [ "$insmod_rc" = 0 ]; then
    insmod_class=zero_unexpected
elif printf '%s' "$insmod_out" | grep -qi 'resource temporarily unavailable'; then
    insmod_class=eagain_expected
elif printf '%s' "$insmod_out" | grep -qi 'disagrees about version'; then
    insmod_class=symbol_version_mismatch
elif printf '%s' "$insmod_out" | grep -qi 'invalid'; then
    insmod_class=invalid_parameters
elif printf '%s' "$insmod_out" | grep -qi 'unknown symbol'; then
    insmod_class=unknown_symbol
fi

if [ "$insmod_class" = symbol_version_mismatch ] || [ "$insmod_class" = unknown_symbol ]; then
    marker "TB371FC_NMI_ABORT reason=module_symbols class=$insmod_class out=$(printf '%s' "$insmod_out" | head -1)"
    exit 4
fi

executed=no
if [ "$started" -ge 1 ] && [ "$finish_overall" -ge 1 ]; then
    executed=yes
fi

if [ -n "$finish_ns" ]; then finish_ms=$(( finish_ns / 1000000 )); else finish_ms=0; fi
delta_ms=$(( t2_end - t2_start ))
marker "TB371FC_NMI_T2_EXECUTED executed=$executed start_lines=$started finish_cpu=$finished_cpu insmod_rc=$insmod_rc class=$insmod_class"
marker "TB371FC_NMI_T2_TIMING requested=${WINDOW_S}s finish_ns=${finish_ns:-none} finish_ms=$finish_ms uptime_delta_ms=$delta_ms"

if [ "$executed" != yes ]; then
    marker "TB371FC_NMI_T2_NOT_EXECUTED out=$(printf '%s' "$insmod_out" | head -1)"
    exit 4
fi

# The detector must be watching the CPU that actually ran the test.
cm=$(kv "$CPUMASK")
is_uint "$test_cpu" || { marker "TB371FC_NMI_T2_CPU_UNKNOWN cpu=${test_cpu:-none}"; exit 4; }
cpumask_has_cpu "$cm" "$test_cpu"
case $? in
    0) marker "TB371FC_NMI_T2_CPU cpu=$test_cpu cpumask=$cm watched=yes" ;;
    1) marker "TB371FC_NMI_T2_CPU_NOT_WATCHED cpu=$test_cpu cpumask=$cm"; exit 4 ;;
    *) marker "TB371FC_NMI_T2_CPUMASK_UNPARSABLE cpumask=${cm:-unreadable}"; exit 4 ;;
esac

waited=0
while [ "$waited" -lt "$REPORT_WAIT_S" ]; do
    if log_since "$idx" | grep -qiE "$hard_re"; then break; fi
    sleep 1
    waited=$(( waited + 1 ))
done

report=$(log_since "$idx" | grep -iE "$hard_re" || :)
soft=$(log_since "$idx" | grep -iE "$soft_re" || :)
marker "TB371FC_NMI_T2_SOFT lines=$(printf '%s' "$soft" | grep -c .)"
if [ -n "$report" ]; then
    marker 'TB371FC_NMI_T2_REPORT'
    printf '%s\n' "$report"
else
    marker "TB371FC_NMI_T2_NOPROBE report=none extra_wait=${waited}s"
fi
printf '%s\n' 'TB371FC_NMI_T2_IRQS'
pmu_counters

# Was the hardware watchdog fed while the CPU was masked?  A private instance
# is used, so only watchdog_ping events are in the buffer.
feed=unverified
if [ "$trace_on" = 1 ] && [ -n "$feed_path" ] && [ -r "$feed_path" ]; then
    feed=$(awk -v a="$(( t2_start / 1000 ))" -v b="$(( t2_end / 1000 ))" '
        /watchdog_ping/ {
            ts = $4; sub(/:.*/, "", ts);
            if (ts + 0 >= a - 1 && ts + 0 <= b + 1) n++
        }
        END { printf "%d", n + 0 }' "$feed_path" 2>/dev/null)
fi
marker "TB371FC_NMI_T2_FEED watchdog_pings_in_window=${feed:-unverified}"

marker "TB371FC_NMI_T2_END uptime=$(kv "$UPTIME")"

if [ -z "$report" ]; then
    marker 'TB371FC_NMI_VERDICT=no_hardlockup_report'
    exit 3
fi

# Item 8: if feeding cannot be verified, no further IRQ-off window is allowed
# and no success may be claimed.
if ! is_uint "$feed" || [ "$feed" -lt 1 ]; then
    marker "TB371FC_NMI_FEED_UNVERIFIED value=${feed:-unverified} stage_aborted=t3"
    marker 'TB371FC_NMI_VERDICT=feed_unverified'
    exit 6
fi

# ------------------------------------------------------------------------- T3
# Reverse control.  It has to actually run and stay silent; neither is optional.
marker "TB371FC_NMI_T3_BEGIN gap=${GAP_S}s"
sleep "$GAP_S"
idx=$(log_lines)

printf '0\n' > "$NMI_WD" 2>/dev/null || :
off=$(kv "$NMI_WD")
if [ "$off" != 0 ]; then
    marker "TB371FC_NMI_T3_DISARM_FAILED readback=${off:-unreadable}"
    marker 'TB371FC_NMI_VERDICT=t3_disarm_failed'
    exit 5
fi
marker "TB371FC_NMI_T3_ARMED nmi_watchdog=$off"

t3_start=$(uptime_ms)
insmod_out3=$(insmod "$module" disable_irq=1 time_secs="$WINDOW_S" iterations=1 all_cpus=0 2>&1)
insmod_rc3=$?
t3_end=$(uptime_ms)
sleep "$SETTLE_S"

slice3=$(log_since "$idx")
started3=$(printf '%s\n' "$slice3" | grep -c 'test_lockup: START pid=')
finish_ns3=$(printf '%s\n' "$slice3" | sed -n 's/.*test_lockup: FINISH in \([0-9][0-9]*\) ns.*/\1/p' | head -1)
executed3=no
if [ "$started3" -ge 1 ] && [ -n "$finish_ns3" ]; then
    executed3=yes
fi
marker "TB371FC_NMI_T3_EXECUTED executed=$executed3 insmod_rc=$insmod_rc3 uptime_delta_ms=$(( t3_end - t3_start ))"

if [ "$executed3" != yes ]; then
    marker "TB371FC_NMI_T3_NOT_EXECUTED out=$(printf '%s' "$insmod_out3" | head -1)"
    marker 'TB371FC_NMI_VERDICT=t3_not_executed'
    exit 5
fi

report3=$(log_since "$idx" | grep -iE "$hard_re" || :)
if [ -n "$report3" ]; then
    marker 'TB371FC_NMI_T3_REPORT=fired'
    printf '%s\n' "$report3"
    printf '%s\n' "$saved_nmi_wd" > "$NMI_WD" 2>/dev/null || :
    marker 'TB371FC_NMI_VERDICT=t3_unexpected_report'
    exit 5
fi
marker 'TB371FC_NMI_T3_REPORT=none'
printf '%s\n' 'TB371FC_NMI_T3_IRQS'
pmu_counters

printf '%s\n' "$saved_nmi_wd" > "$NMI_WD" 2>/dev/null || :
marker "TB371FC_NMI_T3_END uptime=$(kv "$UPTIME") nmi_watchdog=$(kv "$NMI_WD")"

marker 'TB371FC_NMI_VERDICT=verified'
exit 0
