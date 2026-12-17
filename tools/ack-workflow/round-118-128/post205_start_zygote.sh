#!/system/bin/sh
echo "=== POST205 CLEAN ZYGOTE START uptime=$(cat /proc/uptime) ==="
echo "=== DRM ==="
for f in status enabled dpms modes; do
  [ -r "/sys/class/drm/card0-DSI-1/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/drm/card0-DSI-1/$f)"
done
echo "=== BACKLIGHT ==="
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
echo "=== PROCS_BEFORE ==="
ps -A -o PID,USER,ARGS | grep -iE 'surfaceflinger|bootanim|hwcomposer|zygote|system_server|power' | grep -v grep
echo "=== HB_BEFORE ==="
dmesg | grep TB371FC_HB | tail -n 5
echo "=== STARTING_ZYGOTE_CLEAN ==="
setprop ctl.start zygote
setprop ctl.start zygote_secondary
sleep 2
echo "after_start: zy=$(pidof zygote64 zygote) ss=$(pidof system_server) sf=$(pidof surfaceflinger) ba=$(pidof bootanim)"
