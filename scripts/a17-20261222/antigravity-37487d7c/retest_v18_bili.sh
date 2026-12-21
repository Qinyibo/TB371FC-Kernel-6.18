#!/system/bin/sh
set -u
am force-stop tv.danmaku.bili
sleep 0.5
monkey -p tv.danmaku.bili -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 4
input tap 280 100
sleep 0.8
input text '2000%sHDR'
sleep 0.3
input keyevent 66
sleep 3
input tap 800 300
sleep 6
echo "=== OPENED 2000NIT ==="
logcat -d -t 800 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|VIDIOC_QBUF|reportError" | tail -n 12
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
sleep 8
RX1=$(awk '/wlan0:/{print $2}' /proc/net/dev)
echo "=== RX_DELTA=$((RX1 - RX0)) ==="
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC ==="
logcat -d -t 2000 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|VIDIOC_QBUF|reportError|hdr10-plus|raw\.hdr-static\.mastering\.max|raw\.color\.transfer" | tail -n 30
echo "=== SF ==="
dumpsys SurfaceFlinger | grep -E "dataspace=BT2020|sourceCrop=.*3840|composition=|whitePointNits" | head -n 10
echo "=== DRI0 ==="
grep -E "plane\[45\]|format=|crtc-pos=" /sys/kernel/debug/dri/0/state | head -n 6
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms|underrun|James Audio DSP|flags: 0000" | head -n 10
