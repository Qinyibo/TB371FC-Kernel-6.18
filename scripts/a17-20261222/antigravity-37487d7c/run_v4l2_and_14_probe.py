import json, sys
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, adb, root, sh

d = Pair(); t = d.u
probe = SCR / "probes" / "v4l2_probe"
adb("-t", t, "push", probe, "/data/local/tmp/v4l2_probe", timeout=15)
print("=== 1. #19 VENUS V4L2 ENUM_FMT & CONTROLS ===")
out = root(t, "chmod 755 /data/local/tmp/v4l2_probe && /data/local/tmp/v4l2_probe; rm -f /data/local/tmp/v4l2_probe")
print(out)
(SCR / "v4l2_probe_live.txt").write_text(out, encoding="utf-8")

print("=== 2. CHECK BENCH THERMALS & GPU/CPU FREQS (before vs after V09b) ===")
b48 = json.loads((SCR / "bench_before48.json").read_text(encoding="utf-8"))
b144 = json.loads((SCR / "bench_after_v09b_144.json").read_text(encoding="utf-8"))
for lbl, j in [("before48", b48), ("after_v09b_144", b144)]:
    print(f"--- {lbl} after ---")
    for line in j["after"].splitlines():
        if any(k in line for k in ("policy", "3d00000.gpu", "cpu0-thermal", "cpu7-top", "mm8013", "Total missed", "HWC missed", "GPU missed")):
            print(" ", line)

print("=== 3. CHECK #14 GPU DEVFREQ TUNABLES & CURRENT SETTINGS ===")
print(root(t, """
ls -la /sys/class/devfreq/3d00000.gpu/
for f in polling_interval min_freq max_freq cur_freq trans_stat; do
  [ -r "/sys/class/devfreq/3d00000.gpu/$f" ] && echo "[$f] $(cat /sys/class/devfreq/3d00000.gpu/$f)"
done
ls -la /sys/class/devfreq/3d00000.gpu/simple_ondemand/ 2>/dev/null || true
"""))

print("=== 4. CHECK #15 SMMU / #20 VENUS / #16 DISPLAY PROPS ===")
print(root(t, """
dmesg | grep -iE 'smmu.*fault|iommu.*fault|venus.*err|kgsl.*fault|qcom-venus' | tail -n 15 || true
echo "DISPLAY_PROPS:"
getprop | grep -E 'debug\.sf\.'
"""))
