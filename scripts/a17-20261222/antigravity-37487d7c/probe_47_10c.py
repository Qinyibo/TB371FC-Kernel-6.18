import subprocess
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== SYSTEMUI PATH & SHA ==='
pm path com.android.systemui
ls -la $(pm path com.android.systemui | cut -d: -f2)
sha256sum $(pm path com.android.systemui | cut -d: -f2)
echo '=== SYSTEMUI VERSION / FLAGS ==='
dumpsys package com.android.systemui | grep -E 'codePath=|versionCode=|versionName=|pkgFlags=|flags=' | head -8
dumpsys statusbar | head -25
echo '=== SYSTEMUI OVERLAYS ==='
cmd overlay list com.android.systemui 2>&1 || true
echo '=== PPS / SMB1396 / IIO / MM8013 READ-ONLY ==='
cat /sys/module/tb371fc_smb1396_pps/parameters/enable
ls -la /sys/module/tb371fc_smb1396_pps/parameters/
for p in /sys/class/power_supply/*; do
  echo "--- $p ($(cat $p/type 2>/dev/null)) ---"
  cat $p/uevent 2>/dev/null | head -20
done
echo '=== IIO CHANNELS ==='
for d in /sys/bus/iio/devices/iio:device*; do
  echo "--- $d ($(cat $d/name 2>/dev/null)) ---"
  for f in $d/*usb_in* $d/*temp* $d/*vbat* $d/*die*; do
    [ -e "$f" ] && echo "  $(basename $f)=$(cat $f 2>/dev/null)"
  done
done
echo '=== SMB1396 DT & DRIVER ==='
find /proc/device-tree -iname '*smb1396*' 2>/dev/null
ls -la /sys/bus/i2c/devices/16-0034 2>/dev/null || true
cat /sys/bus/i2c/devices/16-0034/uevent 2>/dev/null || true
echo '=== DONE ==='
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=25)
print(p.stdout.decode('utf-8', 'replace'))
if p.stderr:
    print('STDERR:', p.stderr.decode('utf-8', 'replace')[:400])
