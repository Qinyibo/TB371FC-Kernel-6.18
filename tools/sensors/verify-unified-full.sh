#!/system/bin/sh
echo "=== BASIC & CMDLINE ==="
cat /proc/uptime
uname -a
cat /proc/cmdline
echo "sys.boot_completed=$(getprop sys.boot_completed)"
echo "init.svc.tb371fc_boot_media=$(getprop init.svc.tb371fc_boot_media)"

echo "=== CPUFREQ & CPUIDLE ==="
for p in 0 4 7; do
  d=/sys/devices/system/cpu/cpufreq/policy$p
  echo "policy$p driver=$(cat $d/scaling_driver 2>/dev/null) gov=$(cat $d/scaling_governor 2>/dev/null) cur=$(cat $d/scaling_cur_freq 2>/dev/null) min=$(cat $d/cpuinfo_min_freq 2>/dev/null) max=$(cat $d/cpuinfo_max_freq 2>/dev/null)"
done
echo "cpuidle_driver=$(cat /sys/devices/system/cpu/cpuidle/current_driver 2>/dev/null)"
for s in /sys/devices/system/cpu/cpu0/cpuidle/state*; do
  [ -d "$s" ] && echo "$(basename $s): name=$(cat $s/name) usage=$(cat $s/usage)"
done

echo "=== DISPLAY, TOUCH, CAMERA, WIFI ==="
for c in /sys/class/drm/card*-DSI-*; do
  echo "$c status=$(cat $c/status 2>/dev/null) modes=$(tr '\n' ' ' < $c/modes 2>/dev/null)"
done
dumpsys SurfaceFlinger | grep -E "renderFrameRate|activeConfig|refresh-rate|fps" | head -n 12 || true
for inp in /sys/class/input/input*/name; do
  echo "input: $(cat $inp)"
done
dumpsys media.camera | grep -E "Number of camera|CameraDevice|Resource" | head -n 10 || true
cat /dev/tb371fc-boot-media.log 2>/dev/null || true
ip -brief link show wlan0 2>/dev/null || true

echo "=== REMOTEPROCS ==="
for r in /sys/class/remoteproc/remoteproc*; do
  [ -d "$r" ] && echo "$(basename $r): name=$(cat $r/name) state=$(cat $r/state)"
done

echo "=== VENUS & CODEC2 ==="
ls -la /dev/video* 2>/dev/null || true
service check android.hardware.media.c2.IComponentStore/v4l2
ps -A -o PID,USER,ARGS | grep -E "c2|media\.swcodec|tb371fc_c2" | grep -v grep || true
dumpsys media.player | grep -E "c2\.v4l2" | head -n 10 || true

echo "=== 4x TFA9894 QS AUDIO ==="
cat /proc/asound/cards 2>/dev/null || true
for i in 34 35 36 37; do
  echo "15-00$i driver=$(readlink /sys/bus/i2c/devices/15-00$i/driver 2>/dev/null || echo NONE)"
done
sha256sum /vendor/lib/hw/audio.primary.kona.so /vendor/firmware/tfa98xx_QS.cnt 2>/dev/null || true
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 2>/dev/null || true

echo "=== SENSORS & HALL LID ==="
ls -d /mnt/vendor/persist/sensors/registry 2>&1 || true
ps -A -o PID,USER,ARGS | grep -E "hexagonrpcd|hall-lid|pd-mapper|sensors" | grep -v grep || true
ls -la /dev/uinput /dev/fastrpc* 2>/dev/null || true
dumpsys sensorservice | grep -E "Total|bu52053|bmi3x0|tcs3408|Hall" | head -n 25 || true
getevent -lp 2>/dev/null | grep -E "add device|name:|SW_LID|0000 \(Switch" | head -n 20 || true

echo "=== SLPI / TFA98XX / PERSIST DMESG DETAILS ==="
dmesg | grep -iE 'tfa98|cnt|container|firmware|slpi|remoteproc0|hexagon|TB371FC_SENSORS' | head -n 60 || true

echo "=== BLUETOOTH (BTLINUX + HCI0) ==="
ls -la /sys/class/bluetooth /sys/class/rfkill 2>/dev/null || true
ps -A -o PID,USER,ARGS | grep -i bluetooth | grep -v grep || true
service check android.hardware.bluetooth.IBluetoothHci/default
dumpsys bluetooth_manager | head -n 45 || true

echo "=== AUTOCONFIG & CLEAN INIT CHECK ==="
cat /run/tb371fc/autoconfig.result 2>/dev/null || true
logcat -d -t 200 2>/dev/null | grep -cE "BiometricScheduler|qvrd|sxrd|ims_rtp_daemon|wfdhdcp|qspmhal|dsp@1\.0" || true
dmesg | grep -iE "qca|hci0|Bluetooth:|uinput|tfa98|FirstTFA|venus|fastrpc|slpi|adsp|tb371fc" | tail -n 50 || true
