#!/bin/sh
set -u
echo "=== 1. Switch to 4K SDR (1520, 1300) ==="
input tap 1520 1300
sleep 6
echo "4K RX bytes:"
grep wlan0 /proc/net/dev
dumpsys media.audio_flinger | grep -E "Standby:" | head -n 1
logcat -d -t 500 | grep -E "V4L2Decoder:|Need [0-9]+ output" | tail -n 6 || true
echo "=== 2. Switch to HDR 真彩 (show controls -> quality -> HDR) ==="
sleep 5
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
input tap 1520 1170
RX0=$(awk '/wlan0:/{print $2}' /proc/net/dev)
for i in 1 2 3 4 5; do
    sleep 2
    RXN=$(awk '/wlan0:/{print $2}' /proc/net/dev)
    DIFF=$((RXN - RX0))
    RX0=$RXN
    echo "t=$((i*2))s rx_delta=${DIFF}B"
done
echo "=== 3. Check V4L2 + CCodec + IJK + SF + DRI0 ==="
logcat -d -t 2000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|hdr-static|hdr10-plus|raw\.color\.|P010|NV12|coded\.pl\.profile|IJKMEDIA:.*(fail|onFailed|give up|hdr=)|Need [0-9]+ output" | tail -n 35 || true
dumpsys SurfaceFlinger | grep -E "dataspace=.*(BT2020|PQ|HLG|ST2084)|AB30|composition=" | head -n 15 || true
grep -E "plane\[|fb=[1-9]|format=|modifier=" /sys/kernel/debug/dri/0/state | head -n 20 || true
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms" | head -n 4 || true
screencap -p /data/local/tmp/bhdr_sci.png
ls -la /data/local/tmp/bhdr_sci.png
