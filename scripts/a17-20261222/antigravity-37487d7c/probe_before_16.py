import sys
from pathlib import Path
SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh

d = Pair(); t = d.u
print('=== 1. VKPROFILES LOGCAT ON TU03 ===')
print(sh(t, "logcat -d -s vkprofiles:V | head -n 50 || true"))
print('=== 2. GPU DEVFREQ & DEVNODE DETAILS ===')
print(root(t, "ls /sys/class/devfreq/; for g in /sys/class/devfreq/*; do echo \"[$g] gov=$(cat $g/governor 2>/dev/null) cur=$(cat $g/cur_freq 2>/dev/null) min=$(cat $g/min_freq 2>/dev/null) max=$(cat $g/max_freq 2>/dev/null)\"; cat $g/available_frequencies 2>/dev/null; done"))
print('=== 3. GFXINFO BASELINE (48Hz) ===')
for pkg in ('com.android.systemui', 'com.android.launcher3'):
    print(f'--- {pkg} ---')
    print(sh(t, f"dumpsys gfxinfo {pkg} | grep -E 'Total frames|Janky frames|percentile|Number Missed Vsync|Slow UI|Slow issue|GPU|framestats' | head -n 20 || true"))
print('=== 4. CHECK POWER PROFILE / THERMALS / SCHEDULER ===')
print(sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=|pacesetter|mWorkDuration|Total missed|HWC missed|GPU missed|touchTimer' | head -n 20"))
print('=== 5. CHECK VENUS ENCODER NODE SUPPORT (via python ioctl VIDIOC_ENUM_FMT!) ===')
print(root(t, "for n in /dev/video*; do echo NODE=$n NAME=$(cat /sys/class/video4linux/$(basename $n)/name 2>/dev/null); done"))
print('=== 6. CHECK FRAMEWORKS/BASE RRO IDMAP ===')
print(root(t, "ls -la /data/resource-cache/ | grep -i -E 'TB371FC|Framework' || true"))
print(root(t, "idmap2 dump --idmap-path $(ls /data/resource-cache/*TB371FCFramework* | head -n 1) 2>&1 || true"))
