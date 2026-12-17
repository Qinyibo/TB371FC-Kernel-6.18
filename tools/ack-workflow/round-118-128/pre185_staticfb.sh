#!/system/bin/sh
echo "=== PRE185 VERIFY uptime=$(cat /proc/uptime) ==="
echo "=== CMDLINE ==="
cat /proc/cmdline
echo "=== WDT_PROBE_DMESG ==="
dmesg | grep -iE 'pseudo-NMI|GICv3|NMI watchdog|TB371FC_WDT_PROBE|armv8_pmuv3|hardlockup|ramoops|pstore' | head -n 50
echo "=== INTERRUPTS_T0 ==="
grep -iE 'NMI|PMU|wdt_bark|IPI|arch_timer|pmu' /proc/interrupts
sleep 3
echo "=== INTERRUPTS_T3 ==="
grep -iE 'NMI|PMU|wdt_bark|IPI|arch_timer|pmu' /proc/interrupts
echo "=== WATCHDOG0_SYSFS ==="
echo "pidof_watchdogd=$(pidof watchdogd)"
for f in state timeout pretimeout pretimeout_governor available_governors identity bootstatus; do
  [ -r "/sys/class/watchdog/watchdog0/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/watchdog/watchdog0/$f)"
done
echo "=== SYSCTL_PARAMS ==="
for p in /proc/sys/kernel/watchdog_thresh /proc/sys/kernel/nmi_watchdog /proc/sys/kernel/soft_watchdog /proc/sys/kernel/panic_on_rcu_stall /sys/module/rcupdate/parameters/rcu_cpu_stall_timeout; do
  [ -r "$p" ] && echo "  $p=$(cat $p)"
done
echo "=== PSTORE_AND_BACKLIGHT_PRE ==="
ls -la /sys/fs/pstore/ 2>&1
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
echo "=== STOP SF/BOOTANIM/COMPOSER FOR STATIC FB CONTROL ==="
setprop debug.sf.nobootanimation 1
setprop ctl.stop bootanim
setprop ctl.stop surfaceflinger
setprop ctl.stop vendor.hwcomposer-3
sleep 2
echo "after_stop: sf=$(pidof surfaceflinger) ba=$(pidof bootanim) hwc=$(pgrep -f hwcomposer)"
