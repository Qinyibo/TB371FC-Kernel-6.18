#!/system/bin/sh
echo "=== 1. CRASH / TOMBSTONE / ANR HISTORY ==="
ls -lt /data/tombstones/ 2>/dev/null | head -n 12
ls -lt /data/anr/ 2>/dev/null | head -n 8
for t in $(ls -t /data/tombstones/tombstone_*.pb 2>/dev/null | head -n 1); do echo "pb_present=$t"; done
for t in $(ls -t /data/tombstones/tombstone_* 2>/dev/null | grep -v '\.pb$' | head -n 5); do
  echo "--- $t ---"
  grep -m 6 -E '^(Cmdline|pid:|signal |Abort message|    #00 |    #01 )' "$t" 2>/dev/null
done
echo "--- logcat crash tail ---"
logcat -d -b crash 2>/dev/null | grep -E 'FATAL EXCEPTION|Process:|signal [0-9]|Abort message|SIGSYS|SIGSEGV|SIGABRT' | tail -n 20

echo "=== 2. ABI / GRAPHICS (64-bit vs 32-bit EGL/VULKAN/GRALLOC) ==="
echo "abilist=$(getprop ro.product.cpu.abilist) abilist32=$(getprop ro.product.cpu.abilist32) zygote=$(getprop ro.zygote)"
echo "hwui.renderer=$(getprop debug.hwui.renderer) egl=$(getprop ro.hardware.egl) vulkan=$(getprop ro.hardware.vulkan)"
ls -la /vendor/lib64/egl/ /vendor/lib/egl/ /vendor/lib64/hw/vulkan* /vendor/lib/hw/vulkan* /vendor/lib64/hw/gralloc* /vendor/lib/hw/gralloc* 2>&1
dumpsys SurfaceFlinger 2>/dev/null | grep -E 'GLES:|Vulkan|RenderEngine|Wide-Color|HWC|Display 0' | head -n 15

echo "=== 3. MEDIA CODECS (C2/OMX) & DRM & HAL HEALTH ==="
lshal --neat 2>/dev/null | grep -E 'graphics|media\.c2|drm|camera|audio|gatekeeper|keymaster|keymint|biometrics|memtrack|thermal|power' | head -n 40
echo "--- AIDL services ---"
service list 2>/dev/null | grep -E 'codec2|drm|keymint|gatekeeper|biometrics|camera|audio|graphics|allocator|composer' | head -n 25

echo "=== 4. MEMORY / ZRAM / PSI / LMKD / DMA_HEAP ==="
free -m
cat /proc/swaps
ls -la /dev/block/zram* /sys/block/zram* /dev/dma_heap/ 2>&1
cat /proc/pressure/memory 2>&1
getprop | grep -E 'ro\.lmk\.|persist\.sys\.lmk|dalvik\.vm\.heap' | head -n 20

echo "=== 5. WEBVIEW / KEYSTORE / STORAGE / NETWORK ==="
dumpsys webviewupdate 2>/dev/null | head -n 12
ls -la /dev/tun /dev/fuse /dev/binder /dev/hwbinder /dev/vndbinder 2>&1
getprop | grep -E 'sys\.fuse|ro\.crypto|ro\.treble|ro\.vndk' | head -n 12

echo "=== 6. TOP REMAINING AVC DENIALS & KERNEL ERRORS ==="
dmesg | grep -E 'avc:  denied' | tail -n 12
dmesg | grep -i -E 'segfault|SIGSYS|oom-killer|Out of memory|adreno|kgsl|msm_gpu|venus|camss|binder:.*failed' | tail -n 15
