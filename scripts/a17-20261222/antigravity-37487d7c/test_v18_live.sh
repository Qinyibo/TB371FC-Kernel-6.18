#!/system/bin/sh
set -u
echo "=== RESTART C2 SERVICE ==="
kill 591
sleep 2
ps -A | grep "media.c2-default"
echo "=== VERIFY V18 LIB ==="
sha256sum /vendor/lib64/libv4l2_codec2_components.so
echo "=== OPEN QUALITY MENU & SWITCH TO HDR ==="
# First reopen video cleanly so fresh Bilibili C2 client attaches to new c2 PID
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
input tap 1460 1150
RX0=$(awk '/wlan0:/{print $2}' /proc/net/dev)
sleep 8
RX1=$(awk '/wlan0:/{print $2}' /proc/net/dev)
echo "=== RX_DELTA=$((RX1 - RX0)) ==="
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC ==="
logcat -d -t 2000 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|DecodeComponent|VIDIOC_QBUF|raw\.color\.|hdr10-plus|raw\.hdr-static" | tail -n 35
echo "=== SF ==="
dumpsys SurfaceFlinger | grep -E "dataspace=BT2020|sourceCrop=.*3840|composition=|whitePointNits" | head -n 10
echo "=== DRI0 ==="
grep -E "plane\[45\]|format=|crtc-pos=" /sys/kernel/debug/dri/0/state | head -n 8
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms|underrun|James Audio DSP|flags: 0000" | head -n 10
