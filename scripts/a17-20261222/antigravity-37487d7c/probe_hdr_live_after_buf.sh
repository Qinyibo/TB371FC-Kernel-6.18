#!/bin/sh
set -u
sleep 8
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== V4L2 + CCODEC (latest) ==="
logcat -d -t 6000 | grep -iE "V4L2Decoder:|color-standard|color-transfer|color-range|hdr-static|hdr10-plus|raw\.color\.|P010|NV12|coded\.pl\.profile|output\.hdr-dynamic" | tail -n 60 || true
echo "=== SF LAYER DATASPACE / HDR ==="
dumpsys SurfaceFlinger | grep -B 1 -A 2 -E "dataspace=.*(BT2020|PQ|HLG|ST2084|1048)|BT2020_ITU_PQ|AB30|P010|HDR|dimmingRatio|composition=" | head -n 60 || true
echo "=== SF DISPLAY HDR / WHITEPOINT ==="
dumpsys SurfaceFlinger | grep -E "HWC Support:|activeMode=|hdrOutputType|desiredHdrSdrRatio|colorMode=" | head -n 15 || true
echo "=== DRI0 PLANES & GAMMA_LUT ==="
grep -E "plane\[|crtc=|fb=[1-9]|format=|modifier=|crtc-pos=|GAMMA_LUT|plane_mask" /sys/kernel/debug/dri/0/state | head -n 45 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Process time ms stats:|Sample rate:|HAL frame count:|Standby:" | head -n 10 || true
echo "=== DMESG VENUS/DPU ==="
dmesg | grep -iE "venus|vidc|smmu|underrun|timeout" | tail -n 15 || true
screencap -p /data/local/tmp/bhdr2.png
