#!/system/bin/sh
echo "=== 1. BATTERY & POWER ==="
for f in status capacity voltage_now current_now temp; do
  [ -r "/sys/class/power_supply/mm8013/$f" ] && echo "mm8013.$f=$(cat /sys/class/power_supply/mm8013/$f)"
done
echo "backlight=$(cat /sys/class/backlight/*/brightness 2>/dev/null) / $(cat /sys/class/backlight/*/max_brightness 2>/dev/null)"

echo "=== 2. CPUFREQ & CPUIDLE ==="
for c in 0 4 7; do
  p="/sys/devices/system/cpu/cpu$c"
  echo "cpu$c: gov=$(cat $p/cpufreq/scaling_governor 2>/dev/null) cur=$(cat $p/cpufreq/scaling_cur_freq 2>/dev/null) min=$(cat $p/cpufreq/scaling_min_freq 2>/dev/null) max=$(cat $p/cpufreq/scaling_max_freq 2>/dev/null)"
  for s in $p/cpuidle/state*; do
    [ -d "$s" ] && echo "  $(basename $s) $(cat $s/name 2>/dev/null) dis=$(cat $s/disable 2>/dev/null) usage=$(cat $s/usage 2>/dev/null) time=$(cat $s/time 2>/dev/null)"
  done
done

echo "=== 3. SLEEP & RPMH STATS ==="
echo "mem_sleep=$(cat /sys/power/mem_sleep 2>/dev/null)"
echo "suspend_stats:"
for f in success fail failed_freeze failed_prepare failed_suspend last_failed_dev last_failed_errno; do
  [ -r "/sys/power/suspend_stats/$f" ] && echo "  $f=$(cat /sys/power/suspend_stats/$f)"
done
cat /sys/power/system_sleep/stats 2>/dev/null || echo "no system_sleep/stats"
cat /sys/power/rpmh_stats/master_stats 2>/dev/null || echo "no rpmh_stats"

echo "=== 4. ACTIVE WAKELOCKS & WAKEUP SOURCES ==="
echo "kernel_wakelocks=$(cat /sys/power/wake_lock 2>/dev/null)"
dumpsys power | grep -E 'mWakefulness=|mHoldingDisplaySuspendBlocker=|mHoldingWakeLockSuspendBlocker=|Wake Locks:|PARTIAL_WAKE_LOCK|FULL_WAKE_LOCK|SCREEN_BRIGHT' | head -n 30
if [ -r /sys/kernel/debug/wakeup_sources ]; then
  awk 'NR==1 || ($6+0 > 0) || ($7+0 > 1000) {printf "%-32s act=%-6s ev=%-8s act_ms=%-8s tot_ms=%-8s\n", $1, $2, $3, $6, $7}' /sys/kernel/debug/wakeup_sources | sort -k5 -rn | head -n 15
fi

echo "=== 5. TOP CPU & CRASH/SPAM SERVICES ==="
top -b -n 1 -s 9 2>/dev/null | head -n 22
echo "--- dmesg spam sample (last 30s) ---"
dmesg | tail -n 35

echo "=== 6. TRACING & DIAG OVERHEAD ==="
echo "main_tracing_on=$(cat /sys/kernel/tracing/tracing_on 2>/dev/null)"
for inst in /sys/kernel/tracing/instances/*; do
  [ -d "$inst" ] && echo "inst $(basename $inst): tracing_on=$(cat $inst/tracing_on 2>/dev/null)"
done
ps -A | grep -E 'beacon|guard|watchdog|time_daemon|hexagon|qseecom|diag'

echo "=== 7. GPU / DEVFREQ / THERMAL ==="
for d in /sys/class/devfreq/*; do
  [ -d "$d" ] && echo "devfreq $(basename $d): gov=$(cat $d/governor 2>/dev/null) cur=$(cat $d/cur_freq 2>/dev/null) min=$(cat $d/min_freq 2>/dev/null) max=$(cat $d/max_freq 2>/dev/null)"
done
echo "thermal_zones_count=$(ls -d /sys/class/thermal/thermal_zone* 2>/dev/null | wc -l)"
for z in /sys/class/thermal/thermal_zone0 /sys/class/thermal/thermal_zone1 /sys/class/thermal/thermal_zone2; do
  [ -d "$z" ] && echo "  $(basename $z) $(cat $z/type 2>/dev/null)=$(cat $z/temp 2>/dev/null)"
done

echo "=== 8. IRQ 2s DELTA (TOP 12) ==="
cat /proc/interrupts > /tmp/irq1.txt
sleep 2
cat /proc/interrupts > /tmp/irq2.txt
awk 'NR==FNR{for(i=2;i<=9;i++) a[$1]+=$i; next} {s=0; for(i=2;i<=9;i++) s+=$i; d=s-a[$1]; if(d>2) printf "%6d/2s  %s %s %s %s\n", d, $1, $(NF-2), $(NF-1), $NF}' /tmp/irq1.txt /tmp/irq2.txt | sort -rn | head -n 15
rm -f /tmp/irq1.txt /tmp/irq2.txt
