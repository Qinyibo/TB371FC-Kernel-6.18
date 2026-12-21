import sys
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, root, sh

d = Pair(); t = d.u
print("=== 1. VIDEO NODES & NAMES ===")
print(root(t, "for n in /dev/video*; do b=$(basename $n); echo \"$n -> $(cat /sys/class/video4linux/$b/name 2>/dev/null)\"; done"))
print("=== 2. MEDIA CODEC LIST (HEVC/AVC) ===")
print(sh(t, "dumpsys media.player | grep -E 'c2\\.(v4l2|android)\\.(hevc|avc|vp9|av1)\\.' | sort -u"))
print("=== 3. GPU DEVFREQ & KGSL/MSM DRM ===")
print(root(t, """
for g in /sys/class/devfreq/*; do
  echo "DEVFREQ $(basename $g): gov=$(cat $g/governor 2>/dev/null) cur=$(cat $g/cur_freq 2>/dev/null) min=$(cat $g/min_freq 2>/dev/null) max=$(cat $g/max_freq 2>/dev/null) avail=$(cat $g/available_frequencies 2>/dev/null)"
done
ls -la /sys/kernel/debug/dri/ 2>/dev/null | head -n 10 || true
"""))
print("=== 4. CPU SCHEDUTIL & BOOST ===")
print(root(t, """
for p in /sys/devices/system/cpu/cpufreq/policy*; do
  echo "POL $(basename $p): gov=$(cat $p/scaling_governor) avail=$(cat $p/scaling_available_governors) min=$(cat $p/scaling_min_freq) max=$(cat $p/scaling_max_freq) cur=$(cat $p/scaling_cur_freq)"
  for k in up_rate_limit_us down_rate_limit_us rate_limit_us; do
    [ -f "$p/schedutil/$k" ] && echo "  schedutil/$k=$(cat $p/schedutil/$k)"
  done
done
cat /sys/devices/system/cpu/cpu_boost/* 2>/dev/null || true
ls /sys/module/msm* /sys/module/venus* 2>/dev/null | head -n 20 || true
"""))
print("=== 5. POWERHINT / INTERACTION BOOST / SF PROPS ===")
print(root(t, """
getprop | grep -iE 'debug\.sf\.|ro\.surface_flinger\.|ro\.vendor\.display|vendor\.display|persist\.sys\.sf|ro\.hardware\.(egl|vulkan)|hwui\.' | sort
"""))
print("=== 6. CURRENT IDMAP2 FOR TB371FCFramework ===")
print(root(t, """
for f in /data/resource-cache/*TB371FCFramework*; do
  echo "IDMAP: $f"
  idmap2 dump --idmap-path "$f" 2>&1 || true
done
"""))
print("=== 7. DISPLAY MODES & SETTINGS ===")
print(sh(t, """
echo "min_rr=$(settings get system min_refresh_rate) peak_rr=$(settings get system peak_refresh_rate) user_rr=$(settings get system user_refresh_rate) low_power=$(settings get global low_power)"
dumpsys display | grep -E 'mDefaultRefreshRate|mDefaultPeakRefreshRate|mAllowGroupSwitching|mModeSwitchingType|mSupportedModes|DisplayModeRecord|mVotes' -A 3 | head -n 40
"""))
print("=== 8. DMESG SMMU / VENUS / DRM / GPU ===")
print(root(t, "dmesg | grep -iE 'smmu|iommu|venus|qcom-iris|adreno|drm.*err|gpu.*err|kgsl|fault' | tail -n 30 || true"))
print("=== 9. CMD GPU VKPROFILES ===")
print(sh(t, "cmd gpu vkprofiles 2>&1 | head -n 40 || true"))
