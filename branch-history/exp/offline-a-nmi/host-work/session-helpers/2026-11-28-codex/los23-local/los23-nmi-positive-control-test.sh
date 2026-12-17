#!/bin/bash
# SPDX-License-Identifier: GPL-2.0
#
# Host-side simulation for los23-nmi-positive-control.sh (review round 3).
#
# Runs the real control script against a fake /proc + /sys tree with stub
# insmod/dmesg/sleep commands.  The script under test is never modified: it
# reads TB371FC_NMI_ROOT for every /proc and /sys path.
#
# Every scenario asserts the FINAL EXIT CODE first; markers are only used to
# explain why a code was expected.
#
# Usage: los23-nmi-positive-control-test.sh [PATH-TO-CONTROL-SCRIPT]
set -u

subject=${1:-$(dirname "$0")/los23-nmi-positive-control.sh}
work=${TMPDIR:-/tmp}/tb371fc-nmi-sim.$$
pass=0
fail=0

cleanup() { rm -rf "$work"; }
trap cleanup 0

[ -f "$subject" ] || { echo "subject not found: $subject" >&2; exit 2; }

# ---------------------------------------------------------------- fake environment
make_root() {
    local root=$1
    mkdir -p "$root/proc/sys/kernel" "$root/sys/devices/system/cpu" \
             "$root/sys/class/watchdog/watchdog0" "$root/dev" "$root/bin" "$root/lib" \
             "$root/sys/kernel/tracing/events/watchdog" \
             "$root/sys/kernel/tracing/events/ipi/ipi_entry" \
             "$root/sys/kernel/tracing/instances/tb371fc-nmi"

    printf '120.00 400.00\n' > "$root/proc/uptime"
    printf 'console=ttyGS0 panic=10\n' > "$root/proc/cmdline"
    printf '           CPU0       CPU1       CPU2       CPU3       CPU4       CPU5       CPU6       CPU7\n' > "$root/proc/interrupts"
    printf ' 23:       100        110        120        130        140        150        160        170   GICv3  26 Level     arm-pmu\n' >> "$root/proc/interrupts"
    printf '0-7\n' > "$root/sys/devices/system/cpu/online"
    printf '1\n' > "$root/proc/sys/kernel/nmi_watchdog"
    printf '4\n' > "$root/proc/sys/kernel/watchdog_thresh"
    printf '0-7\n' > "$root/proc/sys/kernel/watchdog_cpumask"
    printf '0\n' > "$root/proc/sys/kernel/hardlockup_panic"
    printf '0\n' > "$root/proc/sys/kernel/hardlockup_all_cpu_backtrace"
    printf 'active\n' > "$root/sys/class/watchdog/watchdog0/state"
    printf '30\n' > "$root/sys/class/watchdog/watchdog0/timeout"
    printf '15\n' > "$root/sys/class/watchdog/watchdog0/pretimeout"
    printf '27\n' > "$root/sys/class/watchdog/watchdog0/timeleft"
    : > "$root/dev/kmsg"
    printf 'kernel module placeholder\n' > "$root/lib/test_lockup.ko"
    printf 'boot: hw perfevents: enabled with armv8_pmuv3 PMU driver, 7 counters available, using NMIs\n' > "$root/dmesg.log"

    # tracefs stand-ins: the instance already exists and holds one ping that
    # falls inside the T2 window (uptime is frozen at 120.00 in the fake tree).
    : > "$root/sys/kernel/tracing/events/watchdog/enable"
    : > "$root/sys/kernel/tracing/events/ipi/ipi_entry/enable"
    : > "$root/sys/kernel/tracing/tracing_on"
    printf '   watchdogd-424  [002] d..1   120.500000: watchdog_ping: watchdog0 err=0\n' \
        > "$root/sys/kernel/tracing/instances/tb371fc-nmi/trace"

    # stubs ------------------------------------------------------------
    cat > "$root/bin/dmesg" <<'EOF'
#!/bin/bash
cat "$TB_SIM_ROOT/dmesg.log"
EOF
    cat > "$root/bin/sleep" <<'EOF'
#!/bin/bash
# "cannot arm" scenario: the first sleep happens in T1, i.e. after the saved
# nmi_watchdog value was read but before T2 arms it.
if [ -n "${TB_SIM_SWAP_NMIWD_ON_SLEEP:-}" ]; then
    c=$TB_SIM_ROOT/.sleeps
    k=$(cat "$c" 2>/dev/null || echo 0); k=$(( k + 1 )); echo "$k" > "$c"
    if [ "$k" -ge "${TB_SIM_SWAP_NMIWD_ON_SLEEP_N:-1}" ] && [ ! -d "$TB_SIM_SWAP_NMIWD_ON_SLEEP" ]; then
        rm -f "$TB_SIM_SWAP_NMIWD_ON_SLEEP"
        mkdir -p "$TB_SIM_SWAP_NMIWD_ON_SLEEP"
    fi
fi
exit 0
EOF
    cat > "$root/bin/uname" <<'EOF'
#!/bin/bash
echo 6.18.64-tb371fc-android16-firststage
EOF
    cat > "$root/bin/modinfo" <<'EOF'
#!/bin/bash
echo "6.18.64-tb371fc-android16-firststage SMP preempt mod_unload modversions aarch64"
EOF
    cat > "$root/bin/rmmod" <<'EOF'
#!/bin/bash
exit 0
EOF
    cat > "$root/bin/insmod" <<'EOF'
#!/bin/bash
mode=${TB_SIM_MODE:-normal}
log=$TB_SIM_ROOT/dmesg.log
cnt=$TB_SIM_ROOT/.calls
n=$(cat "$cnt" 2>/dev/null || echo 0); n=$(( n + 1 )); echo "$n" > "$cnt"

# "cannot disable" scenario: after T2 has armed the watchdog, replace the
# sysctl with a directory so the T3 write and read-back fail.
if [ -n "${TB_SIM_SWAP_NMIWD:-}" ] && [ "$n" -ge 2 ] && [ ! -d "$TB_SIM_SWAP_NMIWD" ]; then
    rm -f "$TB_SIM_SWAP_NMIWD"
    mkdir -p "$TB_SIM_SWAP_NMIWD"
fi

case "$mode" in
    symmismatch)
        echo "insmod: ERROR: could not insert module: disagrees about version of symbol module_layout" >&2
        exit 1 ;;
    notexecuted)
        echo "insmod: can't insert 'test_lockup.ko': Invalid argument" >&2
        exit 1 ;;
    t3notexecuted)
        if [ "$n" -ge 2 ]; then
            echo "insmod: can't insert 'test_lockup.ko': Invalid argument" >&2
            exit 1
        fi ;;
esac

{
    echo "test_lockup: START pid=77 time=12 +0 ns cooldown=0 +0 ns iterations=1 state=R disable_irq "
    echo "test_lockup: Start on CPU5"
} >> "$log"

want_report=0
case "$mode" in
    normal|t3report|t3notexecuted)
        if [ "$n" -eq 1 ] && [ "$(cat "$TB_SIM_ROOT/proc/sys/kernel/nmi_watchdog" 2>/dev/null)" = 1 ]; then
            want_report=1
        fi
        if [ "$mode" = t3report ] && [ "$n" -ge 2 ]; then want_report=1; fi ;;
    backtraceonly)
        echo "NMI backtrace for cpu 5" >> "$log"
        echo "CPU: 5 PID: 77 Comm: insmod" >> "$log" ;;
esac

if [ "$want_report" = 1 ]; then
    {
        echo "CPU5: Watchdog detected hard LOCKUP on cpu 5"
        echo "CPU: 5 PID: 77 Comm: insmod Not tainted 6.18.64"
        echo "pc : test_wait+0x18/0x30"
        echo "lr : mdelay+0x40/0x60"
    } >> "$log"
fi
if [ "$mode" = normal ] && [ "$n" -eq 1 ]; then
    echo "watchdog: BUG: soft lockup - CPU#5 stuck for 22s! [insmod:77]" >> "$log"
fi
{
    echo "test_lockup: Finish on CPU5 in 12000000000 ns"
    echo "test_lockup: FINISH in 12020000000 ns"
} >> "$log"
echo "insmod: can't insert 'test_lockup.ko': Resource temporarily unavailable" >&2
exit 1
EOF
    chmod +x "$root/bin/"*
}

run_case() {
    local name=$1 mode=$2 root=$3
    shift 3
    local out rc
    out=$(TB_SIM_ROOT="$root" TB_SIM_MODE="$mode" TB371FC_NMI_ROOT="$root" \
          PATH="$root/bin:$PATH" sh "$subject" "$root/lib/test_lockup.ko" "$@" 2>&1)
    rc=$?
    printf '%s' "$out" > "$work/$name.out"
    echo "$rc"
}

check() {
    local name=$1 desc=$2 pattern=$3
    if grep -qE "$pattern" "$work/$name.out"; then
        echo "  PASS $name: $desc"
        pass=$(( pass + 1 ))
    else
        echo "  FAIL $name: $desc (expected /$pattern/)"
        fail=$(( fail + 1 ))
    fi
}

check_no() {
    local name=$1 desc=$2 pattern=$3
    if grep -qE "$pattern" "$work/$name.out"; then
        echo "  FAIL $name: $desc (must not appear: /$pattern/)"
        fail=$(( fail + 1 ))
    else
        echo "  PASS $name: $desc"
        pass=$(( pass + 1 ))
    fi
}

expect_rc() {
    local name=$1 want=$2 got=$3
    if [ "$want" = "$got" ]; then
        echo "  PASS $name: exit $got"
        pass=$(( pass + 1 ))
    else
        echo "  FAIL $name: exit $got (want $want)"
        fail=$(( fail + 1 ))
    fi
}

file_is() {
    local name=$1 path=$2 want=$3 desc=$4
    if [ "$(cat "$path" 2>/dev/null)" = "$want" ]; then
        echo "  PASS $name: $desc"
        pass=$(( pass + 1 ))
    else
        echo "  FAIL $name: $desc (got '$(cat "$path" 2>/dev/null)')"
        fail=$(( fail + 1 ))
    fi
}

mkdir -p "$work"
echo "subject: $subject"
echo "work:    $work"

# ======================================================================= A normal
root=$work/A; make_root "$root"
rc=$(run_case A normal "$root")
echo "[A normal]"
expect_rc A 0 "$rc"
check A "T2 executed from kernel log" 'TB371FC_NMI_T2_EXECUTED executed=yes'
check A "insmod -EAGAIN not treated as load failure" 'class=eagain_expected'
check A "hard lockup report captured" 'TB371FC_NMI_T2_REPORT'
check A "detector line is the watchdog one" 'Watchdog detected hard LOCKUP'
check A "soft lockup separated from the criterion" 'TB371FC_NMI_T2_SOFT lines=1'
check A "test CPU verified against cpumask" 'TB371FC_NMI_T2_CPU cpu=5 cpumask=0-7 watched=yes'
check A "watchdog feed verified inside the window" 'watchdog_pings_in_window=1'
check A "T3 executed" 'TB371FC_NMI_T3_EXECUTED executed=yes'
check A "T3 silent" 'TB371FC_NMI_T3_REPORT=none'
check A "verdict" 'TB371FC_NMI_VERDICT=verified'
check A "measured FINISH duration" 'finish_ms=12020'
check A "watchdog margin source recorded" 'TB371FC_NMI_WDOG state=active timeout=30s'
file_is A "$root/proc/sys/kernel/nmi_watchdog" 1 "nmi_watchdog restored"

# ==================================================================== B noreport
root=$work/B; make_root "$root"
rc=$(run_case B noreport "$root")
echo "[B noreport]"
expect_rc B 3 "$rc"
check B "no-report verdict" 'TB371FC_NMI_VERDICT=no_hardlockup_report'
check B "still executed" 'TB371FC_NMI_T2_EXECUTED executed=yes'
check_no B "T3 never attempted" 'TB371FC_NMI_T3_BEGIN'

# =================================================================== C t3 report
root=$work/C; make_root "$root"
rc=$(run_case C t3report "$root")
echo "[C T3 reported a hardlockup]"
expect_rc C 5 "$rc"
check C "T3 report detected" 'TB371FC_NMI_T3_REPORT=fired'
check C "verdict" 'TB371FC_NMI_VERDICT=t3_unexpected_report'

# ================================================================ D t3 not executed
root=$work/D; make_root "$root"
rc=$(run_case D t3notexecuted "$root")
echo "[D T3 did not run]"
expect_rc D 5 "$rc"
check D "T3 not executed detected" 'TB371FC_NMI_T3_NOT_EXECUTED'
check D "verdict" 'TB371FC_NMI_VERDICT=t3_not_executed'

# ================================================================= E cannot arm NMI
root=$work/E; make_root "$root"
export TB_SIM_SWAP_NMIWD_ON_SLEEP="$root/proc/sys/kernel/nmi_watchdog"
rc=$(run_case E normal "$root")
unset TB_SIM_SWAP_NMIWD_ON_SLEEP
echo "[E nmi_watchdog cannot be armed]"
expect_rc E 4 "$rc"
check E "arm read-back failed" 'TB371FC_NMI_T2_ARM_FAILED'
check_no E "no IRQ-off window was run" 'test_lockup: START'

# ============================================================== F cannot disarm NMI
root=$work/F; make_root "$root"
export TB_SIM_SWAP_NMIWD_ON_SLEEP="$root/proc/sys/kernel/nmi_watchdog"
export TB_SIM_SWAP_NMIWD_ON_SLEEP_N=2
rc=$(run_case F normal "$root")
unset TB_SIM_SWAP_NMIWD_ON_SLEEP TB_SIM_SWAP_NMIWD_ON_SLEEP_N
echo "[F nmi_watchdog cannot be disabled]"
expect_rc F 5 "$rc"
check F "disarm read-back failed" 'TB371FC_NMI_T3_DISARM_FAILED'
check F "verdict" 'TB371FC_NMI_VERDICT=t3_disarm_failed'

# ================================================================ G watchdog inactive
root=$work/G; make_root "$root"
printf 'inactive\n' > "$root/sys/class/watchdog/watchdog0/state"
rc=$(run_case G normal "$root")
echo "[G watchdog inactive]"
expect_rc G 2 "$rc"
check G "refused" 'TB371FC_NMI_SKIPPED reason=watchdog_not_active'
check_no G "nothing executed" 'test_lockup: START'

# ============================================================= H timeout unreadable
root=$work/H; make_root "$root"
rm -f "$root/sys/class/watchdog/watchdog0/timeout"
rc=$(run_case H normal "$root")
echo "[H watchdog timeout unreadable]"
expect_rc H 2 "$rc"
check H "refused" 'TB371FC_NMI_SKIPPED reason=watchdog_timeout_unreadable'

# ==================================================================== I timeleft low
root=$work/I; make_root "$root"
printf '5\n' > "$root/sys/class/watchdog/watchdog0/timeleft"
rc=$(run_case I normal "$root")
echo "[I timeleft too low]"
expect_rc I 2 "$rc"
check I "refused" 'TB371FC_NMI_SKIPPED reason=watchdog_timeleft_low'

# ================================================================= J ping unverified
root=$work/J; make_root "$root"
rm -rf "$root/sys/kernel/tracing"; printf 'not a tracefs mount\n' > "$root/sys/kernel/tracing"
rc=$(run_case J normal "$root")
echo "[J watchdog_ping unverifiable]"
expect_rc J 6 "$rc"
check J "feed unverified" 'TB371FC_NMI_FEED_UNVERIFIED'
check J "verdict" 'TB371FC_NMI_VERDICT=feed_unverified'
check_no J "T3 aborted before the dangerous stage" 'TB371FC_NMI_T3_BEGIN'

# ================================================================= K CPU not watched
root=$work/K; make_root "$root"
printf '0-3\n' > "$root/proc/sys/kernel/watchdog_cpumask"
rc=$(run_case K normal "$root")
echo "[K test CPU outside watchdog_cpumask]"
expect_rc K 4 "$rc"
check K "CPU check failed" 'TB371FC_NMI_T2_CPU_NOT_WATCHED cpu=5 cpumask=0-3'

# ================================================================ L backtrace only
root=$work/L; make_root "$root"
rc=$(run_case L backtraceonly "$root")
echo "[L NMI backtrace without a hardlockup line]"
expect_rc L 3 "$rc"
check L "backtrace is not a report" 'TB371FC_NMI_VERDICT=no_hardlockup_report'

# ============================================================== M symbol mismatch
root=$work/M; make_root "$root"
rc=$(run_case M symmismatch "$root")
echo "[M symbol version mismatch]"
expect_rc M 4 "$rc"
check M "abort recorded" 'TB371FC_NMI_ABORT reason=module_symbols class=symbol_version_mismatch'
file_is M "$root/proc/sys/kernel/nmi_watchdog" 1 "nmi_watchdog untouched"

# ============================================================== N T2 not executed
root=$work/N; make_root "$root"
rc=$(run_case N notexecuted "$root")
echo "[N T2 did not execute]"
expect_rc N 4 "$rc"
check N "not executed" 'TB371FC_NMI_T2_NOT_EXECUTED'

# ================================================================= O bad vermagic
root=$work/O; make_root "$root"
cat > "$root/bin/modinfo" <<'EOF'
#!/bin/bash
echo "5.10.0-other SMP aarch64"
EOF
chmod +x "$root/bin/modinfo"
rc=$(run_case O normal "$root")
echo "[O vermagic mismatch]"
expect_rc O 4 "$rc"
check O "abort recorded" 'TB371FC_NMI_ABORT reason=vermagic module=5.10.0-other'

# ============================================================ P hardlockup_panic=1
root=$work/P; make_root "$root"
printf '1\n' > "$root/proc/sys/kernel/hardlockup_panic"
rc=$(run_case P normal "$root")
echo "[P hardlockup_panic enabled]"
expect_rc P 2 "$rc"
check P "refused" 'TB371FC_NMI_SKIPPED reason=hardlockup_panic_enabled'
check_no P "nothing executed" 'test_lockup: START'

# ==================================================== Q hardlockup_panic unreadable
root=$work/Q; make_root "$root"
rm -f "$root/proc/sys/kernel/hardlockup_panic"
rc=$(run_case Q normal "$root")
echo "[Q hardlockup_panic unreadable: fail closed]"
expect_rc Q 2 "$rc"
check Q "refused" 'TB371FC_NMI_SKIPPED reason=hardlockup_panic_unreadable'

# ============================================== R timeleft absent, ping measured
root=$work/R; make_root "$root"
rm -f "$root/sys/class/watchdog/watchdog0/timeleft"
rc=$(run_case R normal "$root")
echo "[R timeleft absent, margin measured from pings]"
expect_rc R 0 "$rc"
check R "margin source named" 'TB371FC_NMI_PING_SOURCE last_ping=120s'
check R "verdict" 'TB371FC_NMI_VERDICT=verified'

# ================================== S timeleft absent and no ping: fail closed
root=$work/S; make_root "$root"
rm -f "$root/sys/class/watchdog/watchdog0/timeleft"
rm -rf "$root/sys/kernel/tracing"; printf 'not a tracefs mount\n' > "$root/sys/kernel/tracing"
rc=$(run_case S normal "$root")
echo "[S no timeleft and no ping evidence]"
expect_rc S 2 "$rc"
check S "refused" 'TB371FC_NMI_SKIPPED reason=no_margin_evidence'

echo
echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ] || exit 1
echo 'SIMULATION OK'
