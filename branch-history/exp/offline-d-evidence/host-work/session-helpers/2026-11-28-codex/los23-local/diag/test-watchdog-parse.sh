#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
#
# Regression for the watchdog_ping parser, using the REAL test-078 trace.
#
# The fixture is the original watchdog-trace.txt from
# outputs/tb371fc-linux618-android16/local-test-078-ashmem-nmi-collector
# (sha256 3d13562c4b2654b7561b761e24284990cdf498c07a695148a86c15625c229e6c).
# Its last line is:
#   watchdogd-426 [000] ..... 249.238687: watchdog_ping: watchdog0 err=0
#
# Two cases:
#   1. the untouched real log: one instance, last success 249.238687, no fails;
#   2. the same log plus one err=-110 line (clearly marked as derived): the
#      success time must NOT move, the failure must be counted separately.

here=$(cd "$(dirname "$0")" && pwd)
beacon=$here/los23-diag-beacon.sh
fixture=$here/fixtures/watchdog-trace-078.txt
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

test -f "$fixture" || { echo "missing fixture $fixture"; exit 2; }
printf 'fixture sha256: %s\n' "$(sha256sum "$fixture" | awk '{print $1}')"

run_case() {
    name=$1
    trace=$2
    out=$work/$name.out
    TB371FC_DIAG_CONSOLE="$out" \
    TB371FC_DIAG_KMSG="$work/$name.kmsg" \
    TB371FC_DIAG_STATE="$work/state-$name" \
    TB371FC_DIAG_FALLBACK="$work/$name.fb" \
    TB371FC_DIAG_TRACE_FILE="$trace" \
    TB371FC_DIAG_LOOP=1 TB371FC_DIAG_TICK=1 \
        sh "$beacon"
    grep '^WDT ' "$out" | head -1
}

line=$(run_case real "$fixture")
printf 'case1 (real 078): %s\n' "$line"
case $line in
    *'pings_ok=[watchdog0@249.238687] fail=[]'*) ;;
    *) echo "FAIL: real 078 success time not parsed"; exit 1 ;;
esac

cp -- "$fixture" "$work/with-fail.txt"
printf '       watchdogd-426     [000] .....   252.000000: watchdog_ping: watchdog0 err=-110\n' \
    >> "$work/with-fail.txt"
line=$(run_case mixed "$work/with-fail.txt")
printf 'case2 (real 078 + one err=-110): %s\n' "$line"
case $line in
    *'pings_ok=[watchdog0@249.238687]'*) ;;
    *) echo "FAIL: success time moved after a failed ping"; exit 1 ;;
esac
case $line in
    *'fail=[watchdog0 n=1 last=252.000000]'*) ;;
    *) echo "FAIL: failed ping not counted separately"; exit 1 ;;
esac

echo "RESULT: PASS (real 078 trace parses to watchdog0@249.238687; err!=0 kept apart)"
