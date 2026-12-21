import sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import rows, adb, root, sh

rs = rows()
print("ADB_ROWS:", rs)
t = [tid for _, st, tid in rs if st == 'device'][0]

v09_apk = SCR / "v09-overlay" / "TB371FCFramework.apk"
v09b_apk = SCR / "v09b-overlay" / "TB371FCFramework.apk"
adb("-t", t, "push", v09_apk, "/data/local/tmp/v09_test.apk", timeout=15)
adb("-t", t, "push", v09b_apk, "/data/local/tmp/v09b_test.apk", timeout=15)

print("=== 1. IDMAP2 DRY-RUN ON V09 & V09B ===")
print(root(t, r"""
set -e
for name in v09 v09b; do
  echo "--- $name ---"
  rm -f /data/local/tmp/${name}.idmap
  idmap2 create --target-apk-path /system/framework/framework-res.apk \
    --overlay-apk-path /data/local/tmp/${name}_test.apk \
    --idmap-path /data/local/tmp/${name}.idmap --policy vendor --policy system 2>&1 || true
  idmap2 dump --idmap-path /data/local/tmp/${name}.idmap 2>&1 || true
  rm -f /data/local/tmp/${name}.idmap /data/local/tmp/${name}_test.apk
done
"""))

print("=== 2. CHECK CURRENT OVERLAYS.XML ENTRY ===")
print(root(t, "grep -n -A 1 'TB371FCFramework' /data/system/overlays.xml || true"))

print("=== 3. TEST REAL 144 Hz RENDERING ON V08 (TEMP, THEN RESTORE) ===")
sh(t, "input keyevent KEYCODE_WAKEUP; sleep 0.5; wm dismiss-keyguard; sleep 0.4")
print("BEFORE min_rr:", sh(t, "settings get system min_refresh_rate").strip())
sh(t, "settings put system min_refresh_rate 144.0; sleep 0.6")
print("WITH min_rr=144:")
print(sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=' | head -n 4"))
print(sh(t, "dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:|RENDER_FRAME_RATE|VOTE_' | head -n 10"))
sh(t, "settings put system min_refresh_rate 0.0; sleep 0.4; input keyevent KEYCODE_SLEEP")
print("RESTORED min_rr:", sh(t, "settings get system min_refresh_rate").strip())
print("WAKE_AFTER:", sh(t, "dumpsys power | grep -m1 mWakefulness=").strip())

print("=== 4. CHECK V08 TLS PORT ===")
print("ADB_ROWS_AFTER:", rows())
print(root(t, "ip -4 addr show wlan0 2>/dev/null | grep inet || true; getprop service.adb.tls.port || true"))
