#!/bin/sh
set -u
echo "=== LOGCAT CODEC/V4L2/HDR (last 120) ==="
logcat -d -t 8000 | grep -iE "c2\.v4l2|V4L2Dec|CCodec|P010|NV12|color-standard|color-transfer|hdr-static|hdr10|2094|BT2020|HLG|PQ|AB30|tonemap|setHdr" | tail -n 80 || true
echo "=== SF COMPOSITION LIST ==="
dumpsys SurfaceFlinger | sed -n '/Display .* HWC layers:/,/^$/p' | head -n 50 || true
echo "=== SF ACTIVE VIDEO BUFFER ==="
dumpsys SurfaceFlinger | grep -B 4 -A 8 -E "tv\.danmaku\.bili.*SurfaceView|BT2020|ST2084|HLG|HDR|P010|AB30" | head -n 60 || true
echo "=== DRI0 CRTC & PLANES (active) ==="
grep -E "crtc-0|fb=[1-9]|format=|modifier=|plane_mask|GAMMA_LUT|ACTIVE=" /sys/kernel/debug/dri/0/state | head -n 35 || true
echo "=== TAP PLAYER TO SHOW QUALITY ==="
input tap 920 650
sleep 0.6
uiautomator dump /data/local/tmp/ui_player.xml >/dev/null 2>&1 || true
