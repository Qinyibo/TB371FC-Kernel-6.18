import sys
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import run, ADB, rows, root

print("TLS_CONNECT:", run([ADB, "connect", "<LAN_IP>:36043"], 10))
rs = rows()
print("ROWS:", rs)
t = [tid for _, st, tid in rs if st == 'device'][0]
out = root(t, r"""
echo "=== WOWLAN CAPS ==="
iw phy phy0 info | sed -n '/WoWLAN/,/software interface/p'
echo "=== PCI WAKEUP ==="
for d in /sys/bus/pci/devices/0000:00:00.0 /sys/bus/pci/devices/0000:01:00.0 /sys/devices/platform/soc@0/1c00000.pcie; do
  if [ -d "$d" ]; then
    echo "$d: wakeup=$(cat $d/power/wakeup 2>/dev/null) control=$(cat $d/power/control 2>/dev/null)"
  fi
done
echo "=== WPA_SUPPLICANT CMDLINE & CONFIG ==="
ps -A -o PID,ARGS | grep wpa_supplicant | grep -v grep || true
ls -la /vendor/etc/wifi/ /data/vendor/wifi/wpa/ 2>&1 || true
for f in /vendor/etc/wifi/*.conf /data/vendor/wifi/wpa/*.conf; do
  if [ -f "$f" ]; then
    echo "--- $f ---"
    grep -iE 'wowlan|country|pmf|ap_scan|pno|sched_scan|filter' "$f" || echo "(no matching keys)"
  fi
done
echo "=== IEEE80211 LINK & POWERSAVE ==="
iw dev wlan0 link 2>&1 || true
iw dev wlan0 get power_save 2>&1 || true
echo "=== SUSPENDS & SLEEP MODE ==="
echo "success=$(cat /sys/power/suspend_stats/success 2>/dev/null) fail=$(cat /sys/power/suspend_stats/fail 2>/dev/null) last_failed_dev=$(cat /sys/power/suspend_stats/last_failed_dev 2>/dev/null)"
echo "mem_sleep=$(cat /sys/power/mem_sleep 2>/dev/null) state=$(cat /sys/power/state 2>/dev/null)"
echo "=== WAKEUP SOURCES (wifi/pcie/pm8xxx/dwc3/tcpm) ==="
grep -iE '1c00000|0000:01:00|ath11k|pcie|mhi|pm8xxx|dwc3|tcpm|wlan' /sys/kernel/debug/wakeup_sources 2>/dev/null | head -n 20 || true
echo "=== DMESG EARLY DISPLAY / BOOT / ATH11K / WOW ==="
dmesg | grep -iE 'dsi_get_phy|ath11k|qca6390|wow|PM: suspend|PM: resume' | tail -n 20 || true
echo "=== WIFI OVERLAYS / POWER_SAVE ==="
cmd wifi status 2>&1 | head -n 20 || true
echo "=== CHECK V12overlay PATH ==="
ls -la /vendor/etc/wifi/ 2>&1 || true
""")
print(out)
(SCR / "w01_live_audit.txt").write_text(out, encoding="utf-8")
