#!/system/bin/sh
echo "=== DISPLAY ==="
dumpsys display | grep -E "DisplayDeviceInfo|mState=" | head -n 15
echo "=== ACTIVITY_TOP ==="
dumpsys activity top | grep -E "ACTIVITY|ResumedActivity|mFocusedApp" | head -n 15
echo "=== BACKLIGHT ==="
cat /sys/class/backlight/5-0011/brightness /sys/class/backlight/5-0011/bl_power
echo "=== PS ==="
ps -A | grep -iE "zygote|system_server|surfaceflinger|launcher|systemui"
echo "=== DMESG_TAIL ==="
dmesg | tail -n 60
