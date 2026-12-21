#!/bin/sh
set -u
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== ACTIVE CODEC ==="
dumpsys media.player | grep -B 2 -A 35 -iE "Decoder \"c2\.|active|mName=|raw\.color|hdr-static|hdr10-plus|pixel-format|output-format|color-standard|color-transfer|color-range|size|frame-rate|profile" | grep -v "supports$" | head -n 90 || true
echo "=== MEDIA CODEC INSTANCES ==="
dumpsys media.resource_manager | head -n 45 || true
echo "=== SF HDR & COMPOSITION ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|HDR|hdr|PQ|HLG|BT2020|AB30|P010|RGBA_1010102|inputDataspace|outputDataspace|composition=" | head -n 60 || true
echo "=== DRI0 PLANES ==="
grep -E "plane\[|crtc=|fb=|format=|modifier=|crtc-pos=|GAMMA_LUT|CTM" /sys/kernel/debug/dri/0/state | head -n 60 || true
echo "=== AUDIO ==="
dumpsys media.audio_flinger | grep -E "Process time ms stats:|Sample rate:|HAL frame count:|Output devices:|Standby:|Effect chain|James Audio|DynamicsProcessing" | head -n 20 || true
