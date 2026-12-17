#!/system/bin/sh
echo "=== POST185 VERIFY uptime=$(cat /proc/uptime) ==="
echo "boot_completed=$(getprop sys.boot_completed) bootanim=$(getprop init.svc.bootanim)"
echo "pids: sf=$(pidof surfaceflinger) ba=$(pidof bootanim) hwc=$(pgrep -f hwcomposer) ss=$(pidof system_server)"
echo "=== DRM ==="
for f in status enabled dpms modes; do
  [ -r "/sys/class/drm/card0-DSI-1/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/drm/card0-DSI-1/$f)"
done
echo "=== BACKLIGHT ==="
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
echo "=== DISPLAY_DUMPSYS ==="
dumpsys display 2>&1 | grep -E 'DisplayDeviceInfo|mDisplayInfo|renderFrameRate|supportedModes' | head -n 20
echo "=== SURFACEFLINGER_DISPLAY_ID ==="
dumpsys SurfaceFlinger --display-id 2>&1 | head -n 40
echo "=== DISPLAY_AND_NMI_INTERRUPTS_T0 ==="
grep -iE 'NMI|PMU|wdt_bark|mdss|dpu|dsi|ae00000|ae01000|ae94000|ae96000|kgsl|adreno' /proc/interrupts
sleep 3
echo "=== DISPLAY_AND_NMI_INTERRUPTS_T3 ==="
grep -iE 'NMI|PMU|wdt_bark|mdss|dpu|dsi|ae00000|ae01000|ae94000|ae96000|kgsl|adreno' /proc/interrupts
echo "=== RECENT_HB ==="
dmesg | grep -E 'TB371FC_HB|TB371FC_TAKEOVER|TB371FC_FDT|TB371FC_SNAP|dpu error|kgsl|adreno|smmu' | tail -n 30
