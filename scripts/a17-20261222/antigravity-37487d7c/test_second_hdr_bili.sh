#!/bin/sh
set -u
input tap 1350 2600
sleep 9
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC (latest) ==="
logcat -d -t 4000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|hdr-static|hdr10-plus|raw\.color\.|P010|NV12|coded\.pl\.profile|IJKMEDIA: func_run_sync|Need [0-9]+ output buffers" | tail -n 45 || true
echo "=== SF LAYER DATASPACE / HDR ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|BT2020|ST2084|PQ|HLG|AB30|P010|dimmingRatio|composition=|whitePointNits" | head -n 45 || true
echo "=== DRI0 PLANES ==="
grep -E "plane\[|crtc=|fb=[1-9]|format=|modifier=|crtc-pos=|plane_mask" /sys/kernel/debug/dri/0/state | head -n 35 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms stats:" | head -n 6 || true
screencap -p /data/local/tmp/bhdr5.png
