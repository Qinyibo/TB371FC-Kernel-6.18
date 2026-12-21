import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh

d = Pair()
t = d.u

print('=== 1. TB371FCFramework RRO PATH, OVERLAY STATE, HASH ===')
print(root(t, "find /vendor /product /system -iname '*TB371FCFramework*' -o -iname '*framework-res*' 2>/dev/null | head -n 30"))
print(sh(t, "cmd overlay list android | head -n 30"))
print(root(t, "ls -laZ /vendor/overlay/ 2>/dev/null; sha256sum /vendor/overlay/*.apk /vendor/overlay/*/*.apk 2>/dev/null || true"))
print(sh(t, "dumpsys display | grep -A 35 'DisplayModeDirector' | head -n 45"))

print('=== 2. SF RENDER RATE, DURATIONS, MISSED FRAMES ===')
print(sh(t, "dumpsys SurfaceFlinger | grep -E 'renderRate=|activeMode=|Total missed|HWC missed|GPU missed|mWorkDuration|app phase:|SF phase:|pacesetterDisplayId' | head -n 25"))

print('=== 3. CPU & GPU GOVERNORS / FREQS / THERMAL ===')
print(root(t, "for p in /sys/devices/system/cpu/cpufreq/policy*; do echo $p $(cat $p/scaling_governor) cur=$(cat $p/scaling_cur_freq) max=$(cat $p/scaling_max_freq) avail=$(cat $p/scaling_available_governors); done"))
print(root(t, "ls -la /sys/class/devfreq/ 2>/dev/null; for g in /sys/class/devfreq/*; do echo $g gov=$(cat $g/governor 2>/dev/null) cur=$(cat $g/cur_freq 2>/dev/null) max=$(cat $g/max_freq 2>/dev/null) avail=$(cat $g/available_frequencies 2>/dev/null); done"))
print(root(t, "cat /sys/class/thermal/thermal_zone*/type 2>/dev/null | tr '\\n' ' '; echo; cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | tr '\\n' ' '; echo"))

print('=== 4. VENUS VIDEO NODES & MEDIA_CODECS ENCODERS ===')
print(root(t, "ls -la /dev/video* 2>/dev/null; for v in /sys/class/video4linux/video*; do echo $v $(cat $v/name 2>/dev/null); done"))
print(sh(t, "dumpsys media.player | grep -E 'Encoder \"|Decoder \"|video/hevc|video/avc' | head -n 50"))
print(root(t, "grep -rn -i -E 'hevc|265' /vendor/etc/media_codecs*.xml 2>/dev/null | head -n 35"))

print('=== 5. GPU / EGL / VULKAN LIVE SUMMARY (TU03) ===')
print(sh(t, "dumpsys gpu | head -n 50"))
print(sh(t, "getprop ro.hardware.egl ro.hardware.vulkan ro.gfx.driver.1 ro.board.platform; ls -la /vendor/lib64/egl/ /vendor/lib64/hw/*vulkan* 2>/dev/null"))
print(sh(t, "cmd gpu vkprofiles 2>&1 | head -n 45 || true"))

print('=== 6. CHECK SETTINGS REFRESH RATE ===')
print(sh(t, "settings get system min_refresh_rate; settings get system peak_refresh_rate; settings get global low_power; settings get system user_refresh_rate"))
