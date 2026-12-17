echo "=== startup and services ==="
for prop in sys.boot_completed init.svc.vendor.bluetooth-btlinux init.svc.vendor.sensors-hal-2-0-multihal init.svc.vendor.fps_hal init.svc.vendor.gatekeeper-1-0 init.svc.vendor.tb371fc_hall_lid init.svc.vendor.tb371fc_c2_v4l2; do echo "$prop=$(getprop "$prop")"; done
service check android.hardware.media.c2.IComponentStore/v4l2
for r in /sys/class/remoteproc/remoteproc*;do echo "$(cat "$r/name")=$(cat "$r/state")";done
echo "=== display input and memory ==="
dumpsys SurfaceFlinger |grep "GLES:"
dumpsys display |grep -E "mActiveModeId=|DisplayModeRecord\{mMode=" |sed -n '1,3p'
grep MemTotal /proc/meminfo
grep "N: Name" /proc/bus/input/devices
ls /sys/class/backlight
echo "=== power storage and connectivity ==="
ls /sys/class/power_supply
cat /sys/class/power_supply/pm8150b-usb/usb_type
cat /sys/class/power_supply/ctn730-stylus-wlc/present
cat /sys/class/power_supply/mm8013/capacity
ls /sys/class/ieee80211
cmd wifi status |sed -n '1p'
dumpsys bluetooth_manager |grep -E "^  state: |Bluetooth crashed"
cat /sys/class/devfreq/1d84000.ufshc/{governor,cur_freq}
cat /sys/class/devfreq/3d00000.gpu/{governor,cur_freq}
cat /sys/devices/system/cpu/cpufreq/policy*/scaling_max_freq
cat /sys/block/sda/queue/scheduler
cat /sys/block/sda/queue/read_ahead_kb
echo "=== camera sensors and audio ==="
ls /sys/class/leds
dumpsys media.camera|grep -i "Number of camera devices"
dumpsys sensorservice |grep -Ei "bmi3x0 (Accelerometer|Gyroscope)" |sed -n '1,4p'
cat /proc/asound/cards
cat /proc/asound/pcm
for p in /sys/module/snd_soc_tfa98xx/parameters/{fw_name,qs_group,tb371fc_probe_only} /sys/module/tb371fc_firstcard_listen/parameters/qs_group; do echo "$p=$(cat "$p")"; done
echo "=== actual payloads ==="
sha256sum /vendor/lib/modules/snd-soc-tfa98xx.ko /vendor/lib/hw/audio.primary.kona.so /apex/com.android.hardware.media.c2.v4l2/lib64/libv4l2_codec2_components.so
echo "=== kernel and crash scan ==="
dmesg|grep -Ei 'kernel panic|Oops:|rcu.*stall|hung task|ufs.*I/O error|venus.*fatal|unknown symbol|disagrees about| BUG:|WARNING: CPU|unknown parameter|TFA9894 detected|TB371FC_QS_CARD|TB371FC_GROUP|QS_INDEX_OK|CALIBRATION_OK|MTP guard'|sed -E 's/re25=[0-9]+/re25=REDACTED/g'
logcat -b crash -d|grep -E 'Fatal signal|FATAL EXCEPTION|readbtaddress|Abort message:' |tail -12
