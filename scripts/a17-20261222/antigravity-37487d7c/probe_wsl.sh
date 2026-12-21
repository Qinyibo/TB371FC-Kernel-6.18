#!/usr/bin/env bash
set -euo pipefail
echo "=== DISK ==="
df -h / /var/tmp /root /mnt/e 2>/dev/null || true
echo "=== ROOT DIRS ==="
ls -la /root /var/tmp /var/tmp/role47-01a293b9/ubuntu/work 2>/dev/null | head -n 90 || true
echo "=== AOSP SUBTREES ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/external 2>/dev/null | head -n 60 || true
echo "--- hw/interfaces/audio ---"
ls -la /var/tmp/role47-01a293b9/ubuntu/work/hardware/interfaces/audio 2>/dev/null | head -n 30 || true
echo "--- device/lenovo ---"
ls -la /var/tmp/role47-01a293b9/ubuntu/work/device/lenovo 2>/dev/null | head -n 30 || true
echo "--- frameworks/native/libs/tonemap ---"
ls -la /var/tmp/role47-01a293b9/ubuntu/work/frameworks/native/libs/tonemap 2>/dev/null | head -n 30 || true
echo "--- frameworks/av/media/libeffects ---"
ls -la /var/tmp/role47-01a293b9/ubuntu/work/frameworks/av/media/libeffects 2>/dev/null | head -n 30 || true
echo "--- vendor-tu03-hwc02-dc / apex ---"
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc/ 2>/dev/null || true
echo "=== BUILD TOOLS ==="
for t in git cmake ninja clang clang++ gcc python3 cargo rustc java javac gradle curl; do
  command -v "$t" 2>/dev/null || echo "MISSING: $t"
done
echo "=== CHECK AOSP SOONG / NDK / OUT ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/out /var/tmp/role47-01a293b9/ubuntu/work/prebuilts/ndk 2>/dev/null | head -n 30 || true
echo "=== CHECK NETWORK ==="
curl -I -sS --max-time 5 https://github.com/ 2>&1 | head -n 5 || echo "NO_NET"
