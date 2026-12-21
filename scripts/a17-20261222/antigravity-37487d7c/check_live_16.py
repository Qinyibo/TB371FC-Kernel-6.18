import hashlib, sys, zipfile
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, adb, sh

d = Pair()
t = d.u
print("DEVICE:", t, "TAG:", d.tag)
live_apk = SCR / "live_TB371FCFramework.apk"
r = adb("-t", t, "pull", "/vendor/overlay/TB371FCFramework.apk", str(live_apk), timeout=15)
print("PULL:", r)
b = live_apk.read_bytes()
print("LIVE_APK:", len(b), hashlib.sha256(b).hexdigest())
with zipfile.ZipFile(live_apk) as z:
    print("LIVE_ZIP:", z.namelist())
    for n in z.namelist():
        if n.upper().endswith((".RSA", ".EC", ".DSA")):
            cert = SCR / "live_cert.rsa"
            cert.write_bytes(z.read(n))
            print("CERT_FILE:", n, len(z.read(n)))
cand = Path(r"E:\TB371FC-Repair-1219\live-1221-fc-r5\perf\16-candidate-unsigned.apk")
print("CAND_APK:", cand.stat().st_size, hashlib.sha256(cand.read_bytes()).hexdigest())
print("=== CURRENT STATE ===")
print(sh(t, r"""
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
echo "WAKE=$(dumpsys power | grep -m1 'mWakefulness=')"
echo "KEYGUARD=$(dumpsys window policy | grep -m3 -E 'showing=|isKeyguard')"
echo "LOCK=$(dumpsys trust | grep -m2 -E 'deviceLocked=' || true)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tail -n 2 || true)"
echo "BAT=$(cat /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now /sys/class/power_supply/battery/status 2>/dev/null | tr '\n' ' ')"
echo "THERM=$(cat /sys/class/thermal/thermal_zone0/temp /sys/class/thermal/thermal_zone1/temp 2>/dev/null | tr '\n' ' ')"
echo "DISPLAY_MODES:"
dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:|mModeSwitchingType:|mAllowGroupSwitching' | head -n 8
echo "SF_RENDER:"
dumpsys SurfaceFlinger | grep -E 'renderRate|activeMode|RefreshRate' | head -n 12
echo "VIDEO_NODES:"
ls -l /dev/video* 2>/dev/null || true
"""))
