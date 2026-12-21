echo "=== C2 PID 578 LOG ==="
logcat -d --pid=578 | tail -n 60
echo "=== BILI 00:05:06 ==="
logcat -d --pid=2979 | grep -E "00:05:06|00:05:16" | head -n 50
echo "=== MEDIA.METRICS ALL C2 ==="
dumpsys media.metrics | grep "codec:c2" | tail -n 10
echo "=== FOCUS & ACTIVE MEDIA ==="
dumpsys window displays | grep -E "mCurrentFocus|mFocusedApp"
echo "=== CHECK CURRENT SCREEN HDR/AB30/PLANES ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|usesClientComposition=|AB30|colorMode=|HWC Support:" | head -n 20
grep -E "plane\[|fb=|format=" /sys/kernel/debug/dri/0/state 2>/dev/null | head -n 25 || true
echo "=== CHECK DUMPSYS DISPLAY MODE HDR ==="
dumpsys display | grep -m 1 "hdrCapabilities "
echo "=== CHECK V4L2 FMT ON /dev/video* (read-only) ==="
ls -la /dev/video*
