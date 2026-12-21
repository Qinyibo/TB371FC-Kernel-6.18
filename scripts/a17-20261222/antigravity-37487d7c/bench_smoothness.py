import json, re, statistics, sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, root, sh

label = sys.argv[1]
out_path = SCR / f"bench_{label}.json"

d = Pair()
t = d.u

def read_sys_snapshot():
    s = root(t, r"""
echo "===TIME==="
date +%s.%N
echo "===DISP==="
dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:|mModeSwitchingType:|mAllowGroupSwitching|activeMode=|renderRate=' | head -n 10
echo "===SF==="
dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=|mWorkDuration|mReadyDuration|Total missed|HWC missed|GPU missed|touchTimer|app phase|SF phase|pacesetter' | head -n 20
echo "===CPU==="
for p in /sys/devices/system/cpu/cpufreq/policy*; do
  echo "$(basename $p) gov=$(cat $p/scaling_governor 2>/dev/null) cur=$(cat $p/scaling_cur_freq 2>/dev/null) max=$(cat $p/scaling_max_freq 2>/dev/null)"
done
echo "===DEVFREQ==="
for g in /sys/class/devfreq/*; do
  echo "$(basename $g) gov=$(cat $g/governor 2>/dev/null) cur=$(cat $g/cur_freq 2>/dev/null) max=$(cat $g/max_freq 2>/dev/null)"
done
echo "===THERM==="
for z in /sys/class/thermal/thermal_zone*; do
  ty=$(cat $z/type 2>/dev/null)
  case "$ty" in *cpu*|*gpuss*|*battery*|*skin*|*mm8013*|*ddr*|*soc*) echo "$ty=$(cat $z/temp 2>/dev/null)";; esac
done
echo "===BAT==="
for k in capacity voltage_now current_now status temp; do
  echo "$k=$(cat /sys/class/power_supply/battery/$k 2>/dev/null)"
done
echo "===DMESG_ERR==="
dmesg | grep -iE 'smmu|iommu.*fault|kgsl.*fault|venus.*err|adreno.*err|drm.*err|dsi.*err' | tail -n 10 || true
""")
    return s

def parse_gfxinfo(txt):
    res = {}
    for line in txt.splitlines():
        m = re.search(r"Total frames rendered:\s*(\d+)", line)
        if m: res["total_frames"] = int(m.group(1))
        m = re.search(r"Janky frames:\s*(\d+)\s*\(([\d.]+)%\)", line)
        if m: res["janky_frames"] = int(m.group(1)); res["janky_pct"] = float(m.group(2))
        m = re.search(r"Janky frames \(legacy\):\s*(\d+)\s*\(([\d.]+)%\)", line)
        if m: res["janky_legacy"] = int(m.group(1)); res["janky_legacy_pct"] = float(m.group(2))
        m = re.search(r"(\d+)th percentile:\s*(\d+)ms", line)
        if m: res[f"p{m.group(1)}_ms"] = int(m.group(2))
        m = re.search(r"Number Missed Vsync:\s*(\d+)", line)
        if m: res["missed_vsync"] = int(m.group(1))
        m = re.search(r"Number Slow UI thread:\s*(\d+)", line)
        if m: res["slow_ui"] = int(m.group(1))
        m = re.search(r"Number Slow issue draw commands:\s*(\d+)", line)
        if m: res["slow_draw"] = int(m.group(1))
        m = re.search(r"Number Frame deadline missed:\s*(\d+)", line)
        if m: res["deadline_missed"] = int(m.group(1))
        m = re.search(r"50th gpu percentile:\s*(\d+)ms", line)
        if m: res["gpu_p50_ms"] = int(m.group(1))
        m = re.search(r"90th gpu percentile:\s*(\d+)ms", line)
        if m: res["gpu_p90_ms"] = int(m.group(1))
        m = re.search(r"95th gpu percentile:\s*(\d+)ms", line)
        if m: res["gpu_p95_ms"] = int(m.group(1))
        m = re.search(r"99th gpu percentile:\s*(\d+)ms", line)
        if m: res["gpu_p99_ms"] = int(m.group(1))
    # Parse PROFILEDATA stale timestamps
    in_pd = False
    stale_fc = stale_gc = valid_rows = 0
    deltas_ms = []
    prev_vsync = None
    for line in txt.splitlines():
        if line.startswith("---PROFILEDATA---"):
            in_pd = not in_pd
            continue
        if in_pd and not line.startswith("Flags,"):
            parts = line.split(",")
            if len(parts) >= 17:
                try:
                    vals = [int(x) for x in parts[:17] if x != ""]
                    if len(vals) < 17: continue
                    flags = vals[0]
                    intended = vals[1]
                    swap_comp = vals[12] if len(vals) > 12 else 0
                    frame_comp = vals[13] if len(vals) > 13 else 0
                    cmd_sub = vals[11] if len(vals) > 11 else 0
                    gpu_comp = vals[15] if len(vals) > 15 else 0
                    # Check header dynamically below instead
                except Exception:
                    pass
    # Safer header-indexed parse
    lines = txt.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("Flags,"):
            cols = l.split(",")
            idx = {c: j for j, c in enumerate(cols)}
            for row in lines[i+1:]:
                if row.startswith("---PROFILEDATA---") or not row.strip():
                    break
                ps = row.split(",")
                if len(ps) < len(cols) - 1:
                    continue
                try:
                    flags = int(ps[idx["Flags"]])
                    iv = int(ps[idx["IntendedVsync"]])
                    fc = int(ps[idx["FrameCompleted"]])
                    sc = int(ps[idx.get("SwapBuffersCompleted", -1)]) if "SwapBuffersCompleted" in idx else 0
                    cs = int(ps[idx.get("CommandSubmissionCompleted", -1)]) if "CommandSubmissionCompleted" in idx else 0
                    gc = int(ps[idx.get("GpuCompleted", -1)]) if "GpuCompleted" in idx else 0
                    if flags == 0 and iv > 0:
                        valid_rows += 1
                        if fc > 0 and sc > 0 and fc < sc: stale_fc += 1
                        if gc > 0 and cs > 0 and gc < cs: stale_gc += 1
                        if prev_vsync is not None and iv > prev_vsync:
                            dt = (iv - prev_vsync) / 1e6
                            if 2.0 <= dt <= 100.0:
                                deltas_ms.append(dt)
                        prev_vsync = iv
                except Exception:
                    continue
            break
    res["profile_valid_rows"] = valid_rows
    res["stale_fc_lt_sc"] = stale_fc
    res["stale_gc_lt_cs"] = stale_gc
    if deltas_ms:
        s = sorted(deltas_ms)
        res["vsync_delta_count"] = len(s)
        res["vsync_delta_med_ms"] = round(statistics.median(s), 3)
        res["vsync_delta_p10_ms"] = round(s[int(0.1 * (len(s) - 1))], 3)
        res["vsync_delta_p90_ms"] = round(s[int(0.9 * (len(s) - 1))], 3)
    return res

def parse_sf_timeline(txt):
    # SurfaceFlinger dumpsys --frametimeline or SurfaceFlinger latency
    actual_deltas = []
    janky = 0
    total = 0
    prev_p = None
    for line in txt.splitlines():
        if "Display not ON" in line:
            continue
        if "app=" in line or "sf=" in line:
            pass
    return None

def am_start_wait(comp):
    out = sh(t, f"am start -W -n {comp} 2>&1")
    m_tot = re.search(r"TotalTime:\s*(\d+)", out)
    m_wait = re.search(r"WaitTime:\s*(\d+)", out)
    m_st = re.search(r"LaunchState:\s*(\S+)", out)
    return {
        "launch_state": m_st.group(1) if m_st else None,
        "total_ms": int(m_tot.group(1)) if m_tot else None,
        "wait_ms": int(m_wait.group(1)) if m_wait else None,
    }

data = {"label": label, "ts": time.time(), "before": read_sys_snapshot()}

# Wake screen, dismiss non-secure keyguard, stay awake briefly
sh(t, "input keyevent KEYCODE_WAKEUP; sleep 0.6; wm dismiss-keyguard; sleep 0.6; svc power stayon usb")
wake_check = sh(t, "dumpsys power | grep -m1 mWakefulness=; dumpsys window policy | grep -m1 showing=")
data["wake_check"] = wake_check.strip()

# Reset gfxinfo & force-stop settings for clean cold start
sh(t, "am force-stop com.android.settings; dumpsys SurfaceFlinger --latency-clear >/dev/null 2>&1 || true")
for pkg in ("com.android.settings", "com.android.launcher3", "com.android.systemui"):
    sh(t, f"dumpsys gfxinfo {pkg} reset >/dev/null 2>&1 || true")
time.sleep(0.5)

# 1. Cold & Warm launch of Settings (#13)
data["settings_cold"] = am_start_wait("com.android.settings/.Settings")
time.sleep(0.8)
mid_sf = sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=|Total missed|HWC missed|GPU missed' | head -n 10")
data["mid_sf_settings"] = mid_sf.strip()

# 2. Scroll Settings list smoothly & back (fixed swipes: 8 down + 8 up) — captures overscroll & frame pacing (#16, #12)
t0 = time.monotonic()
for _ in range(5):
    sh(t, "input swipe 1400 1300 1400 450 220")
    time.sleep(0.35)
# Hit bottom overscroll and immediately try reverse drag (#12)
sh(t, "input swipe 1400 1300 1400 300 150; sleep 0.08; input swipe 1400 500 1400 1350 200")
time.sleep(0.35)
for _ in range(5):
    sh(t, "input swipe 1400 450 1400 1300 220")
    time.sleep(0.35)
data["scroll_elapsed_s"] = round(time.monotonic() - t0, 2)

# Sample active renderRate while animating (continuous swipe)
sh(t, "input swipe 1400 1300 1400 450 900 &")
time.sleep(0.3)
data["active_render_rate"] = sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=' | head -n 4").strip()
time.sleep(0.8)

# 3. Home -> Recents -> Settings warm (#11, #13)
recents_runs = []
warm_runs = []
for i in range(4):
    sh(t, "input keyevent KEYCODE_HOME")
    time.sleep(0.55)
    sh(t, "input keyevent KEYCODE_APP_SWITCH")
    time.sleep(0.75)
    sh(t, "input swipe 1800 900 900 900 250")
    time.sleep(0.45)
    w = am_start_wait("com.android.settings/.Settings")
    warm_runs.append(w)
    time.sleep(0.45)
data["settings_warm"] = warm_runs

# 4. Pull gfxinfo framestats while awake
data["gfxinfo"] = {}
for pkg in ("com.android.settings", "com.android.launcher3", "com.android.systemui"):
    raw = sh(t, f"dumpsys gfxinfo {pkg} framestats")
    data["gfxinfo"][pkg] = parse_gfxinfo(raw)

# Also sample FrameTimeline summary (compact)
data["sf_frametimeline_tail"] = sh(t, "dumpsys SurfaceFlinger --frametimeline 2>&1 | tail -n 30").strip()
data["after"] = read_sys_snapshot()

# Restore quiet sleeping state
sh(t, "input keyevent KEYCODE_HOME; svc power stayon false; input keyevent KEYCODE_SLEEP")
time.sleep(0.5)
data["restored_wake"] = sh(t, "dumpsys power | grep -m1 mWakefulness=").strip()

out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
print("=== SUMMARY:", label, "===")
print("WAKE_CHECK:", data["wake_check"])
print("ACTIVE_RATE:", data["active_render_rate"])
print("SETTINGS_COLD:", data["settings_cold"])
print("SETTINGS_WARM:", data["settings_warm"])
for pkg, g in data["gfxinfo"].items():
    print(f"GFX[{pkg}]:", {k: v for k, v in g.items()})
print("RESTORED:", data["restored_wake"])
