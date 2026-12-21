#!/bin/sh
set -u
input tap 1520 1170
sleep 6
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC ==="
logcat -d -t 5000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|color-range|hdr-static|hdr10-plus|raw\.color\.|output\.hdr-dynamic|P010|NV12|profile =" | tail -n 45 || true
echo "=== SF LAYER DATASPACE / HDR ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|BT2020|ST2084|PQ|HLG|AB30|P010|hdrSdrRatio|dimmingRatio|composition=|whitePointNits" | head -n 45 || true
echo "=== SF HWC LAYERS ==="
dumpsys SurfaceFlinger | grep -B 1 -A 10 "tv\.danmaku\.bili" | head -n 40 || true
echo "=== DRI0 PLANES ==="
grep -E "plane\[|crtc=|fb=[1-9]|format=|modifier=|crtc-pos=|GAMMA_LUT|plane_mask" /sys/kernel/debug/dri/0/state | head -n 45 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Process time ms stats:|Sample rate:|HAL frame count:|Standby:" | head -n 10 || true
screencap -p /data/local/tmp/bhdr.png
