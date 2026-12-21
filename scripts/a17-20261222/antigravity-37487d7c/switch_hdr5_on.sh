#!/bin/sh
set -u
input tap 1520 1170
sleep 10
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC (last 55) ==="
logcat -d -t 5000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|hdr-static|hdr10-plus|raw\.color\.|P010|NV12|coded\.pl\.profile|IJKMEDIA: func_run_sync|Need [0-9]+ output buffers" | tail -n 55 || true
echo "=== SF LAYER DATASPACE / HDR ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|BT2020|ST2084|PQ|HLG|AB30|P010|dimmingRatio|composition=|whitePointNits" | head -n 45 || true
echo "=== DRI0 PLANES ==="
grep -E "plane\[|crtc=|fb=[1-9]|format=|modifier=|crtc-pos=|plane_mask" /sys/kernel/debug/dri/0/state | head -n 35 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time ms stats:" | head -n 6 || true
echo "=== DMESG VENUS/IOMMU (tail 15) ==="
dmesg | grep -iE "venus|vidc|smmu|iommu|underrun|timeout" | tail -n 15 || true
screencap -p /data/local/tmp/bhdr5on.png
