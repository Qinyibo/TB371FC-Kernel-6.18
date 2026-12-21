import json, re, statistics, sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import rows, root, sh, run, ADB

print("ADB_ROWS:", rows())
print("MDNS:", run([ADB, "mdns", "services"], 10))
t = [tid for _, st, tid in rows() if st == 'device'][0]
print("=== QUICK V08 SERVICES & TLS ===")
svc = sh(t, "service list")
names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
missing = [n for n in names if n not in svc]
print("SERVICES_MISSING:", missing)

print("=== CHECK IF V08 ALSO SHOWS EXACT BOOT HIERARCHY ===")
print(root(t, "bootctl get-current-slot; bootctl is-slot-marked-successful 0; getprop ro.boot.verifiedbootstate; getprop sys.boot_completed; settings get global adb_wifi_enabled"))
# Check if toggling adb_wifi_enabled isn't needed — check netstat/ss for adbd tls port
print(root(t, "ss -tlnp 2>/dev/null | grep adbd || cat /proc/net/tcp6 | head -n 10"))

# Run same benchmark as before48 with TEMP min_refresh_rate=144.0 (restored to 0.0 right after!)
def parse_gfx(txt):
    res = {}
    for line in txt.splitlines():
        for pat, key, fn in [
            (r"Total frames rendered:\s*(\d+)", "total_frames", int),
            (r"Janky frames:\s*(\d+)", "janky_frames", int),
            (r"Janky frames:\s*\d+\s*\(([\d.]+)%\)", "janky_pct", float),
            (r"(\d+)th percentile:\s*(\d+)ms", None, None),
            (r"Number Missed Vsync:\s*(\d+)", "missed_vsync", int),
            (r"Number Frame deadline missed:\s*(\d+)", "deadline_missed", int),
            (r"50th gpu percentile:\s*(\d+)ms", "gpu_p50_ms", int),
            (r"99th gpu percentile:\s*(\d+)ms", "gpu_p99_ms", int),
        ]:
            m = re.search(pat, line)
            if m:
                if key: res[key] = fn(m.group(1))
                else: res[f"p{m.group(1)}_ms"] = int(m.group(2))
    lines = txt.splitlines()
    deltas = []
    prev = None
    for i, l in enumerate(lines):
        if l.startswith("Flags,"):
            cols = l.split(",")
            idx = {c: j for j, c in enumerate(cols)}
            for row in lines[i+1:]:
                if row.startswith("---PROFILEDATA---") or not row.strip(): break
                ps = row.split(",")
                if len(ps) < len(cols) - 1: continue
                try:
                    if int(ps[idx["Flags"]]) == 0 and int(ps[idx["IntendedVsync"]]) > 0:
                        iv = int(ps[idx["IntendedVsync"]])
                        if prev is not None and iv > prev:
                            dt = (iv - prev) / 1e6
                            if 2.0 <= dt <= 100.0: deltas.append(dt)
                        prev = iv
                except Exception: pass
            break
    if deltas:
        res["vsync_med_ms"] = round(statistics.median(deltas), 3)
        res["vsync_n"] = len(deltas)
    return res

sh(t, "settings put system min_refresh_rate 144.0; input keyevent KEYCODE_WAKEUP; sleep 0.5; wm dismiss-keyguard; sleep 0.5; svc power stayon usb")
sh(t, "am force-stop com.android.settings")
for pkg in ("com.android.settings", "com.android.launcher3", "com.android.systemui"):
    sh(t, f"dumpsys gfxinfo {pkg} reset >/dev/null 2>&1 || true")
time.sleep(0.4)
cold = sh(t, "am start -W -n com.android.settings/.Settings 2>&1")
m_cold = re.search(r"TotalTime:\s*(\d+)", cold)
time.sleep(0.6)
for _ in range(5):
    sh(t, "input swipe 1400 1300 1400 450 220"); time.sleep(0.35)
sh(t, "input swipe 1400 1300 1400 300 150; sleep 0.08; input swipe 1400 500 1400 1350 200"); time.sleep(0.35)
for _ in range(5):
    sh(t, "input swipe 1400 450 1400 1300 220"); time.sleep(0.35)
sh(t, "input swipe 1400 1300 1400 450 900 &")
time.sleep(0.25)
active_rr = sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=' | head -n 4").strip()
time.sleep(0.8)
warm = []
for _ in range(4):
    sh(t, "input keyevent KEYCODE_HOME"); time.sleep(0.55)
    sh(t, "input keyevent KEYCODE_APP_SWITCH"); time.sleep(0.75)
    sh(t, "input swipe 1800 900 900 900 250"); time.sleep(0.45)
    w = sh(t, "am start -W -n com.android.settings/.Settings 2>&1")
    mw = re.search(r"TotalTime:\s*(\d+)", w)
    warm.append(int(mw.group(1)) if mw else None)
    time.sleep(0.45)
res = {"active_rr": active_rr, "cold_ms": int(m_cold.group(1)) if m_cold else None, "warm_ms": warm, "gfx": {}}
for pkg in ("com.android.settings", "com.android.launcher3", "com.android.systemui"):
    res["gfx"][pkg] = parse_gfx(sh(t, f"dumpsys gfxinfo {pkg} framestats"))
sh(t, "settings put system min_refresh_rate 0.0; input keyevent KEYCODE_HOME; svc power stayon false; input keyevent KEYCODE_SLEEP")
res["restored_min_rr"] = sh(t, "settings get system min_refresh_rate").strip()
(SCR / "bench_temp144_v08.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
print("=== BENCH TEMP 144Hz ON V08 ===")
print(json.dumps(res, indent=2))
