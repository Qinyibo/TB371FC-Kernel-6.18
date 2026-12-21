import sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

d = Pair(); t = d.u
print('ktz cfg hex:', root(t, 'od -An -tx1 /sys/bus/i2c/devices/5-0011/of_node/lenovo,backlight-config'))
print('physicalDisplayId / uniqueId:', sh(t, 'dumpsys display | grep -iE "physicalDisplayId|StablePhysical|uniqueId=|mDefaultDisplay|mBrightnessNits" | head -n 20'))
print('SF display IDs:', sh(t, 'dumpsys SurfaceFlinger --display-id'))
print('brightness setting:', sh(t, 'settings get system screen_brightness; settings get system screen_brightness_mode'))
print('k2 dmesg display:', root(t, 'dmesg | grep -iE "gc|gamma|dither|dspp|ab30|msm_dpu" | head -n 25 || true'))
print('test mixed HDR? check if system has any displayconfig:', root(t, 'ls -la /system/etc/displayconfig /product/etc/displayconfig /odm/etc/displayconfig 2>&1 || true'))
