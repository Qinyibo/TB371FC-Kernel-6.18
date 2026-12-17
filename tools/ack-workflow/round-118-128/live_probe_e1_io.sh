#!/system/bin/sh
echo "=== E1 IO STRESS START uptime=$(cat /proc/uptime) ==="
echo "=== INTERRUPTS_T0 ==="
grep -iE 'msm|mmc|sdhci|arm-pmu|wdt_bark' /proc/interrupts

for w in 1 2 3 4 5 6 7 8; do
  (
    cat /system/priv-app/*/*.apk /system/app/*/*.apk /vendor/overlay/*.apk > /dev/null 2>/dev/null
  ) &
done

dd if=/dev/zero of=/data/local/tmp/io_probe.bin bs=1M count=16 conv=fsync 2>&1
sync
rm -f /data/local/tmp/io_probe.bin
wait
sleep 5

echo "=== E1 IO STRESS END uptime=$(cat /proc/uptime) ==="
echo "=== INTERRUPTS_T1 ==="
grep -iE 'msm|mmc|sdhci|arm-pmu|wdt_bark' /proc/interrupts
echo "=== DMESG_TAIL ==="
dmesg | tail -n 25
echo "E1_IO_SURVIVED_OK"
