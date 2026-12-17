#!/system/bin/sh
set -eu
log=/data/local/tmp/tb371fc-pps-stop-test.log
exec > "$log" 2>&1
param=/sys/module/tb371fc_smb1396_pps/parameters/enable
pump=/sys/class/power_supply/smb1396-cp/online
set -- /sys/class/power_supply/tcpm-source-psy-*
port=$1
bus=/sys/class/power_supply/pm8150b-usb/voltage_now
sample() {
    online=$(cat "$port/online")
    cp=$(cat "$pump")
    printf 'uptime=%s TCPM=%s pump=%s requested_uv=%s measured_vbus_uv=%s\n' "$(cut -d ' ' -f 1 /proc/uptime)" "$online" "$cp" "$(cat "$port/voltage_now")" "$(cat "$bus")"
}
wait_for() {
    desired_online=$1
    desired_pump=$2
    limit=$3
    for i in $(seq "$limit"); do
        sample
        if [ "$online" = "$desired_online" ] && [ "$cp" = "$desired_pump" ]; then return 0; fi
        sleep 1
    done
    return 1
}
trap 'printf "Y\n" > "$param"' EXIT
echo WAITING_PPS
wait_for 2 1 160 || { echo PPS_ENTRY_TIMEOUT; exit 1; }
sleep 3
echo DISABLE_WHILE_ATTACHED
printf 'N\n' > "$param"
wait_for 1 0 15 || { echo FIXED_FALLBACK_TIMEOUT; exit 1; }
echo FIXED_FALLBACK_OBSERVED
sleep 3
printf 'Y\n' > "$param"
wait_for 2 1 20 || { echo PPS_REENTRY_TIMEOUT; exit 1; }
echo WAITING_FOR_DETACH
wait_for 0 0 140 || { echo DETACH_TIMEOUT; exit 1; }
echo DETACH_OFF_OBSERVED
