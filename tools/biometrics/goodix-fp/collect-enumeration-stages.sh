#!/usr/bin/env bash
# Read-only standard enumeration; temporary tracepoints are removed on exit.
# Kept hash-specific to avoid using stale code locations on other images.
set -euo pipefail
a="${ADB:-adb}"
"$a" -d shell sh -s <<'DEVICE'
set -eu
[ "$(getprop ro.boot.hardware)" = tb371fc ]
lib=/vendor/lib64/libgf_hal.so
ca=/vendor/lib64/libgf_ca.so
[ "$(sha256sum "$ca" | cut -d' ' -f1)" = 8bfe6cc8c714d6ae01dc7a8340ba8366c23840a95b106814442af1e8f94c0461 ]
jar=/data/local/tmp/Tb371FpEnumerate-v2.jar
[ "$(sha256sum "$lib" | cut -d' ' -f1)" = 28f75af7a91ee8031cb1166a17b0529ffb521bf68c6351bc17a5c25a7ad2a5d8 ]
[ "$(sha256sum "$jar" | cut -d' ' -f1)" = cee20376b18612c77d3f16bb8426d65e856b2a602077b2550e42b9546e26189d ]
ready() {
    f="$(dumpsys -t 3 fingerprint)" || return 1
    t="$(dumpsys -t 3 trust)" || return 1
    w="$(dumpsys -t 3 window policy)" || return 1
    printf '%s\n' "$f" | grep -Fq 'Current operation: null' &&
    printf '%s\n' "$t" | grep -Eqi 'deviceLocked=(0|false)(,|[[:space:]]|$)' &&
    printf '%s\n' "$w" | grep -Eq '^[[:space:]]*mIsShowing=false[[:space:]]*$' &&
    printf '%s\n' "$w" | grep -Fq 'screenState=SCREEN_STATE_ON'
}
n=0
until ready; do
    n=$((n+1))
    [ "$n" -lt 60 ] || { echo 'not_run: no unlocked, screen-on, idle window'; exit 3; }
    sleep 1
done
svc=android.hardware.biometrics.fingerprint@2.1-service
pid="$(pidof "$svc")"
[ -n "$pid" ]
report() {
  v="$(dumpsys -t 3 fingerprint)"
  printf '%s\n' "$v" | grep -oE '"count":[0-9]+|HAL deaths since last reboot: [0-9]+|Current operation: null|Current operation:' | head -n3
}
echo before:; report
cd /sys/kernel/tracing
p="tb371fp_resume_$$"
inst="instances/$p"
installed=""
mkdir "$inst"
cleanup() {
    if [ -e "$inst/events/$p/enable" ]; then echo 0 > "$inst/events/$p/enable" || :; fi
    rmdir "$inst" || :
    for event in $installed; do echo "-:$p/$event" >> uprobe_events || :; done
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
add_probe() {
    event="$1"; shift
    printf 'p:%s/%s %s\n' "$p" "$event" "$*" >> uprobe_events
    installed="$installed $event"
}
add_probe hal_status "$lib:0x1a8d0" 'rc=%x0:s32'
add_probe hal_count "$lib:0x1a9a4" 'count=%x8:u32'
add_probe ca_enter "$ca:0x2710" 'operation=%x1:u32'
add_probe ca_transport "$ca:0x2e30" 'rc=%x0:s32'
add_probe ca_postfill "$ca:0x3058"
add_probe ca_status "$ca:0x2884" 'rc=%x0:s32'
echo 1 > "$inst/events/$p/enable"
ready || { echo 'not_run: conditions changed before call'; exit 3; }
CLASSPATH="$jar" timeout 5 app_process /system/bin Tb371FpEnumerate
sleep 1
# Report trace events only for the thread that reached the HAL count.
# No response bytes, addresses, fingerprint IDs, or thread IDs are emitted.
awk '
    / (hal_status|hal_count|ca_enter|ca_transport|ca_postfill|ca_status):/ {
        tid=$1
        sub(/.*-/,"",tid)
        if (tid !~ /^[0-9]+$/) next
        if (match($0,/(hal_status|hal_count|ca_enter|ca_transport|ca_postfill|ca_status):/)) {
            event=substr($0,RSTART,RLENGTH-1)
            field=""
            if (match($0,/(operation|rc|count)=-?[0-9]+/)) field=substr($0,RSTART,RLENGTH)
            events[++n]=event (field=="" ? "" : " " field)
            tids[n]=tid
            if (event=="hal_count") { target=tid; hits++ }
        }
    }
    END {
        if (hits!=1) { print "correlation=ambiguous; hal_count_events=" hits+0; exit 0 }
        for (i=1;i<=n;i++) if (tids[i]==target) print events[i]
    }
' "$inst/trace"
if [ "$pid" = "$(pidof "$svc")" ]; then echo hal_process=unchanged; else echo hal_process=changed; fi
echo after:; report
if [ -r /sys/kernel/debug/tb371fc_goodix_diag ]; then grep -m 1 -E '^wrap=[0-9]+ offset=[0-9]+$' /sys/kernel/debug/tb371fc_goodix_diag || :; fi
cleanup
trap - EXIT
if [ ! -e "$inst" ] && ! grep -Fq "$p/" uprobe_events; then echo probes=removed; else exit 5; fi
DEVICE
