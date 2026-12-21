echo "=== MEDIA CODEC / BILI ==="
dumpsys media.metrics | grep -iE "codec|hevc|color|hdr|transfer|profile|range|standard|bili" | tail -n 50
echo "=== SURFACEFLINGER LAYERS & HWC ==="
dumpsys SurfaceFlinger | grep -E "HWC Support:|Hdr Luminance|Display [0-9]+|activeMode|colorMode|Dataspace|Composition|pixelFormat|RGBA_|AB30|hdrSdrRatio|displayBrightnessNits|sdrWhitePointNits|currentLuminanceNits|dimmingStage|Bilibili|tv\.danmaku|SurfaceView|MediaCodec|BT2020|PQ|HLG|ST2086|CTA861|2094|ClientTarget" | head -n 90
echo "=== SF LAYER DETAIL (SurfaceView/bili) ==="
dumpsys SurfaceFlinger --list | grep -iE "bili|surface|player|video|decor" | head -n 25
echo "=== KMS DRI STATE ==="
if [ -r /sys/kernel/debug/dri/0/state ]; then
  grep -E "plane\[|fb=|format=|crtc\[|GAMMA_LUT=|color_encoding|color_range" /sys/kernel/debug/dri/0/state | head -n 60
else
  ls -la /sys/kernel/debug/dri/ 2>&1
  grep -E "plane\[|fb=|format=|crtc\[|GAMMA_LUT=" /d/dri/*/state 2>&1 | head -n 60 || true
fi
echo "=== DISPLAY BRIGHTNESS ==="
dumpsys display | grep -iE "mScreenBrightness|mSdr|mHdr|hdrSdrRatio|nits|ambient|colorMode" | head -n 25
echo "=== LOGCAT HDR/CODEC/HWC ==="
logcat -d | grep -iE "V4L2Decode|CCodec|hdr|st2094|2094|tonemap|HwcDisplay|drm_hwc|Output::pick|color_transfer|color-transfer" | tail -n 50
echo "=== DUMPSYS AUDIO QUICK ==="
dumpsys media.audio_flinger | grep -E "Standby:|Process time|Effect Chains" | head -n 10
