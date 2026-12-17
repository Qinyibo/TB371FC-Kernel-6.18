#!/system/bin/sh
echo "=== PRE185 VERIFY uptime=$(cat /proc/uptime) ==="
echo "=== INTERRUPTS_T0 ==="
grep -iE 'NMI|PMU|wdt_bark|IPI|arch_timer|pmu' /proc/interrupts
sleep 3
echo "=== INTERRUPTS_T3 ==="
grep -iE 'NMI|PMU|wdt_bark|IPI|arch_timer|pmu' /proc/interrupts
echo "=== WATCHDOG0_SYSFS ==="
echo "pidof_watchdogd=$(pidof watchdogd)"
for f in state timeout pretimeout pretimeout_governor; do
  [ -r "/sys/class/watchdog/watchdog0/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/watchdog/watchdog0/$f)"
done
echo "=== BACKLIGHT_PRE ==="
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
echo "=== PROCS_BEFORE_STOP_ZYGOTE ==="
ps -A -o PID,PPID,USER,ARGS | grep -iE 'gpu|kgsl|hwcomposer|surfaceflinger|zygote|system_server|bootanim' | grep -v grep
echo "=== STOP_ZYGOTE_ONLY ==="
setprop ctl.stop zygote
setprop ctl.stop zygote_secondary
sleep 2
echo "after_stop_zygote: zy=$(pidof zygote64 zygote) ss=$(pidof system_server) sf=$(pidof surfaceflinger) ba=$(pidof bootanim) hwc=$(pgrep -f hwcomposer)"
echo "svc: zygote=$(getprop init.svc.zygote) zygote_sec=$(getprop init.svc.zygote_secondary)"
