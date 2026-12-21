import json, sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, root, sh

d = Pair(); t = d.u
out = {}

print("=== 1. IDMAP2 & OVERLAY ===")
out["idmap"] = root(t, """
ls -laZ /vendor/overlay/TB371FCFramework.apk
for f in /data/resource-cache/*TB371FCFramework*; do
  echo "IDMAP: $f"
  idmap2 dump --idmap-path "$f" 2>&1 || true
done
""")
print(out["idmap"])

print("=== 2. DISPLAY MODE DIRECTOR (DEFAULT 144Hz!) ===")
out["display"] = sh(t, """
echo "min_rr=$(settings get system min_refresh_rate) peak_rr=$(settings get system peak_refresh_rate) user_rr=$(settings get system user_refresh_rate) low_power=$(settings get global low_power)"
dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:|mModeSwitchingType:|mAllowGroupSwitching|activeMode=|renderRate=' | head -n 12
""")
print(out["display"])

print("=== 3. ACTIVE RENDER RATE (WAKE + SWIPE) ===")
sh(t, "input keyevent KEYCODE_WAKEUP; sleep 0.5; wm dismiss-keyguard; sleep 0.5")
sh(t, "am start -W -n com.android.settings/.Settings >/dev/null 2>&1; sleep 0.6")
sh(t, "input swipe 1400 1300 1400 450 900 &")
time.sleep(0.25)
out["active_sf_normal"] = sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=' | head -n 4")
time.sleep(0.8)
print("NORMAL:", out["active_sf_normal"])

print("=== 4. LOW_POWER=1 SANITY (SHOULD CAP!) ===")
sh(t, "settings put global low_power 1; sleep 0.6")
sh(t, "input swipe 1400 450 1400 1300 900 &")
time.sleep(0.25)
out["active_sf_lowpower"] = sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=' | head -n 4")
out["dmd_lowpower"] = sh(t, "dumpsys display | grep -E 'mDefaultRefreshRate:|LowPower|REFRESH_RATE_RANGE|VOTE_' | head -n 12")
time.sleep(0.8)
sh(t, "settings put global low_power 0; sleep 0.5")
print("LOW_POWER:", out["active_sf_lowpower"])

print("=== 5. EXPLICIT PEAK_REFRESH_RATE 60 / 120 / RESTORE Infinity ===")
for val in ("60.0", "120.0", "Infinity"):
    if val == "Infinity":
        sh(t, "settings delete system peak_refresh_rate; sleep 0.5")
    else:
        sh(t, f"settings put system peak_refresh_rate {val}; sleep 0.5")
    sh(t, "input swipe 1400 1300 1400 450 700 &")
    time.sleep(0.25)
    rr = sh(t, "dumpsys SurfaceFlinger | grep -m2 -E 'renderRate=|activeMode='")
    time.sleep(0.6)
    print(f"PEAK={val}: {rr.replace(chr(10), ' | ')}")
    out[f"peak_{val}"] = rr

sh(t, "input keyevent KEYCODE_HOME; svc power stayon false; input keyevent KEYCODE_SLEEP")
time.sleep(0.5)

print("=== 6. TOMBSTONES / DMESG / POWER ===")
out["health"] = root(t, """
echo "TOMBSTONES=$(ls -t /data/tombstones | head -n 5 | tr '\\n' ' ')"
echo "DMESG_ERR=$(dmesg | grep -iE 'smmu.*fault|iommu.*fault|kgsl.*fault|drm.*error|adreno.*err|venus.*err' | tail -n 5 || true)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tail -n 1 || true)"
echo "WAKE=$(dumpsys power | grep -m1 mWakefulness=)"
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
""")
print(out["health"])
(SCR / "v09_live_check.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
