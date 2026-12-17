#!/system/bin/sh
echo "=== POST185 VERIFY uptime=$(cat /proc/uptime) ==="
echo "svc: zygote=$(getprop init.svc.zygote) zygote_sec=$(getprop init.svc.zygote_secondary) bootanim=$(getprop init.svc.bootanim) nobootanim=$(getprop debug.sf.nobootanimation)"
echo "=== PROCS ==="
ps -A | grep -iE 'zygote|system_server|surfaceflinger|bootanim|hwcomposer|gpu'
echo "=== DRM ==="
for f in status enabled dpms modes; do
  [ -r "/sys/class/drm/card0-DSI-1/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/drm/card0-DSI-1/$f)"
done
echo "=== BACKLIGHT ==="
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
echo "=== SURFACEFLINGER_DISPLAY_ID ==="
dumpsys SurfaceFlinger --display-id 2>&1 | head -n 30
echo "=== DISPLAY_GPU_NMI_INTERRUPTS_T0 ==="
grep -iE 'NMI|PMU|wdt_bark|mdss|dpu|dsi|ae00000|ae01000|ae94000|ae96000|kgsl|adreno|3d00000' /proc/interrupts
sleep 3
echo "=== DISPLAY_GPU_NMI_INTERRUPTS_T3 ==="
grep -iE 'NMI|PMU|wdt_bark|mdss|dpu|dsi|ae00000|ae01000|ae94000|ae96000|kgsl|adreno|3d00000' /proc/interrupts
echo "=== RECENT_HB ==="
dmesg | grep -E 'TB371FC_HB|TB371FC_TAKEOVER|TB371FC_FDT|TB371FC_SNAP|dpu error|kgsl|adreno|smmu|gmu' | tail -n 35
