#!/bin/sh
set -u
echo "=== BACK + REOPEN VIDEO (clean HDR start) ==="
input keyevent 4
sleep 1.2
input tap 855 394
sleep 10
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC ==="
logcat -d -t 4000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|hdr-static|hdr10-plus|raw\.color\.|P010|NV12|coded\.pl\.profile|IJKMEDIA: func_run_sync" | tail -n 45 || true
echo "=== SF LAYER DATASPACE / HDR ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|BT2020|ST2084|PQ|HLG|AB30|P010|dimmingRatio|composition=|whitePointNits" | head -n 40 || true
echo "=== DRI0 PLANES ==="
grep -E "plane\[|crtc=|fb=[1-9]|format=|modifier=|crtc-pos=|plane_mask" /sys/kernel/debug/dri/0/state | head -n 35 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms stats:|Sample rate:" | head -n 8 || true
screencap -p /data/local/tmp/bhdr4.png
