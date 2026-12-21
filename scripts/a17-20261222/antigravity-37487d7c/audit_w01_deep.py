import subprocess

ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = """
echo '=== WAKEUP & OF_NODE ==='
ls -la /sys/class/net/wlan0/device/of_node/wakeup* 2>&1
for p in /sys/bus/pci/devices/0000:00:00.0 /sys/bus/pci/devices/0000:01:00.0 /sys/bus/platform/devices/1c00000.pcie; do
  echo "--- $p ---"
  cat $p/power/wakeup 2>&1
  cat $p/power/control 2>&1
  cat $p/power/runtime_status 2>&1
done
echo '=== WAKEUP_SOURCES ==='
cat /sys/kernel/debug/wakeup_sources 2>/dev/null | grep -iE 'name|pcie|wifi|ath|mhi|wlan|rtc|usb|typec|tcpm'
echo '=== INTERRUPTS ==='
grep -iE 'PCIe|ath11k|mhi|tcpm|fusb|usb|rtc' /proc/interrupts
echo '=== WPA SUPPLICANT INIT / OVERLAY ==='
find /vendor/etc/init /system/etc/init /vendor/etc/wifi /system/etc/wifi /data/vendor/wifi -maxdepth 3 2>/dev/null | sort
grep -rn 'wpa_supplicant' /vendor/etc/init /system/etc/init 2>/dev/null
cat /vendor/etc/init/android.hardware.wifi.supplicant-service.rc 2>/dev/null
echo '=== OVERLAY STRINGS IN SUPPLICANT ==='
grep -aoE '(/vendor|/system|/data)/[a-zA-Z0-9_./-]*wpa_supplicant[a-zA-Z0-9_./-]*|wowlan_triggers' /vendor/bin/hw/wpa_supplicant 2>/dev/null | sort -u | head -30
echo '=== WPA CONF ==='
cat /data/vendor/wifi/wpa/wpa_supplicant.conf 2>/dev/null | grep -vE 'psk|password|wep_key|identity|sae_password'
echo '=== MODULE PARAMS ath11k ==='
for f in /sys/module/ath11k/parameters/* /sys/module/ath11k_pci/parameters/*; do
  echo "$f=$(cat $f 2>/dev/null)"
done
echo '=== SUSPEND & AUTOSUSPEND ==='
cat /sys/power/mem_sleep
cat /sys/power/autosleep 2>/dev/null
dumpsys power | grep -E 'mWakefulness=|mStayOn=|mHoldingWakeLock|mHalAutoSuspendModeEnabled|mIsPowered=' | head -15
echo '=== ADBD / WIFI ==='
dumpsys adb | grep -E 'tls_port|connected|wifi|enabled' | head -20
settings get global adb_wifi_enabled
settings get global wifi_sleep_policy
echo '=== NET & SOCKETS ==='
cat /sys/class/net/wlan0/address
ip -4 addr show wlan0
ss -tlnp 2>/dev/null || netstat -tlnp 2>/dev/null
echo '=== DONE ==='
""".replace('\r\n', '\n')

res = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=20)
print(res.stdout.decode('utf-8', 'replace'))
if res.stderr:
    print('STDERR:', res.stderr.decode('utf-8', 'replace')[:400])
