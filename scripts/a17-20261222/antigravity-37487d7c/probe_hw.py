import sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

d = Pair(); t = d.u
print('=== 5-0011 BACKLIGHT ===')
print(root(t, 'readlink -f /sys/bus/i2c/devices/5-0011/driver; cat /sys/bus/i2c/devices/5-0011/modalias; tr "\\0" "\\n" < /sys/bus/i2c/devices/5-0011/of_node/compatible; ls /sys/bus/i2c/devices/5-0011/of_node/'))
print('=== DISPLAYCONFIG ===')
print(root(t, 'ls -la /system/etc/displayconfig /vendor/etc/displayconfig 2>&1 || true'))
print('=== DRM DEBUGFS ===')
print(root(t, 'ls -la /sys/kernel/debug/dri/0/ /sys/kernel/debug/dri/0/crtc-0/ /sys/kernel/debug/dri/0/DSI-1/ 2>&1 | head -n 55 || true'))
print('=== PANEL DT ===')
print(root(t, 'ls /proc/device-tree/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0/ || true'))
print('=== PANEL LOG ===')
print(root(t, 'dmesg | grep -iE "nt365|dpu|msm_dsi|backlight|5-0011|dsc|ktz|lm36|aw99" | head -n 35 || true'))
print('=== DRM STATE CRTC/CONN ===')
print(root(t, 'grep -E "^(connector|crtc)\\[" -A 15 /sys/kernel/debug/dri/0/state | head -n 55 || true'))
print('=== HWC / DPU REGDUMP? ===')
print(root(t, 'ls /sys/kernel/debug/dri/0/plane* /sys/kernel/debug/dri/0/mdp* 2>&1 | head -n 30 || true'))
