#!/system/bin/sh
set -u
echo "=== CURRENT 2000NIT HDR META ==="
logcat -d -t 5000 | grep -iE "hdr10-plus|mastering\.max|max-cll|max-fall|transfer = 6" | tail -n 10 || true
echo "=== LAUNCH 4KHDR SEARCH ==="
am force-stop tv.danmaku.bili
sleep 0.5
monkey -p tv.danmaku.bili -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 4
input tap 280 100
sleep 0.8
input text '4KHDR'
sleep 0.3
input keyevent 66
sleep 3
input tap 800 300
sleep 6
echo "=== OPENED 4KHDR ==="
logcat -d -t 1000 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|hdr10-plus|mastering\.max|transfer = 6|VIDIOC_QBUF|reportError" | tail -n 16
input tap 920 550
sleep 0.3
input tap 1785 1040
sleep 1.0
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.6
input tap 1460 1150
RX0=$(awk '/wlan0:/{print $2}' /proc/net/dev)
sleep 6
RX1=$(awk '/wlan0:/{print $2}' /proc/net/dev)
echo "=== RX_DELTA=$((RX1 - RX0)) ==="
echo "=== V4L2 + META ==="
logcat -d -t 2500 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|hdr10-plus|mastering\.max|transfer = 6|VIDIOC_QBUF|reportError" | tail -n 20
echo "=== SF ==="
dumpsys SurfaceFlinger | grep -E "dataspace=BT2020|sourceCrop=.*3840|composition=" | head -n 6
echo "=== DRI0 ==="
grep -E "plane\[45\]|format=|crtc-pos=" /sys/kernel/debug/dri/0/state | head -n 4
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms|underrun|James Audio DSP" | head -n 6
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
am force-stop tv.danmaku.bili
