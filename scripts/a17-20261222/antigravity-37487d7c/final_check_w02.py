import subprocess, re
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== DNS / PING / WGET ==='
ping -c 1 -W 3 223.5.5.5 | tail -2
ping -c 1 -W 3 www.baidu.com 2>&1 | head -3
which wget curl openssl python3 toybox 2>&1 || true
toybox nc -z -w 3 www.gstatic.com 443 && echo 'HTTPS_TCP_443_OK' || echo 'HTTPS_TCP_443_FAIL'
echo '=== TOMBSTONES ==='
ls -lt /data/tombstones | head -8
echo '=== DMESG ERRORS ==='
dmesg | grep -iE 'ath11k.*(err|fail|warn|crash|rddm)|smmu.*fault|dsi_err|dpu.*err|tcpm.*(err|fail)' | tail -20 || true
echo '=== WOW & WAKEUP ==='
iw phy phy0 wowlan show
cat /sys/class/net/wlan0/device/power/wakeup
cat /sys/class/net/wlan0/device/of_node/wakeup-source >/dev/null && echo 'DTB_WAKEUP_SOURCE=OK'
echo '=== TCPM WAKEUP ==='
for p in /sys/class/typec/port0/device/power/wakeup /sys/bus/platform/devices/*typec*/power/wakeup; do
  [ -e "$p" ] && echo "$p=$(cat $p)"
done
echo '=== SCREEN / VOL / BATTERY / UPTIME ==='
dumpsys power | grep -E 'mWakefulness=' | head -2
cmd media_session volume --get --stream 3 2>/dev/null | grep 'volume is'
cat /sys/class/power_supply/mm8013/capacity /sys/class/power_supply/mm8013/voltage_now /sys/class/power_supply/mm8013/temp
cat /proc/uptime
echo '=== SUSPEND STATS ==='
cat /sys/power/suspend_stats/success /sys/power/suspend_stats/fail
echo '=== GTK REKEY LOG ==='
logcat -d | grep -iE 'DRIVER_GTK_REKEY|SET_REKEY_OFFLOAD' | tail -6 || true
echo '=== DONE ==='
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=25)
print(p.stdout.decode('utf-8', 'replace'))
print('=== ADB DEVICES ===')
print(subprocess.run([ADB, 'devices', '-l'], capture_output=True, text=True).stdout.strip())
