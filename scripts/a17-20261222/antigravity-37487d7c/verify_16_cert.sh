#!/usr/bin/env bash
set -euo pipefail
ROOT=/mnt/e/TB371FC-Repair-1219
SCR=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
W=/var/tmp/role47-01a293b9/ubuntu/work
CHROOT=/var/tmp/role47-01a293b9/ubuntu

echo "=== 1. CHECK LIVE CERT VS AOSP SECURITY KEYS ==="
LIVE_FP=$(openssl pkcs7 -inform DER -in "$SCR/live_cert.rsa" -print_certs | openssl x509 -noout -fingerprint -sha256 | tr -d '\r')
echo "LIVE: $LIVE_FP"
for pem in "$W/build/make/target/product/security/"*.x509.pem; do
  fp=$(openssl x509 -in "$pem" -noout -fingerprint -sha256)
  echo "$(basename "$pem"): $fp"
  if [ "$fp" = "$LIVE_FP" ]; then
    echo ">>> EXACT MATCH: $pem <<<"
  fi
done

echo "=== 2. CHECK APKSIGNER, ZIPALIGN, AAPT2 IN CHROOT ==="
ls -la "$W/out/host/linux-x86/framework/apksigner.jar" "$W/out/host/linux-x86/bin/zipalign" "$W/out/host/linux-x86/bin/aapt2" 2>&1 || true
ls -d "$W/prebuilts/jdk/jdk21/linux-x86" "$W/prebuilts/jdk/jdk17/linux-x86" 2>&1 || true

echo "=== 3. CHECK SF & HWUI PATCH TARGETS IN AOSP ==="
ls -la "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp" \
       "$W/frameworks/base/libs/hwui/FrameInfo.cpp" 2>&1 || true
ls -la "$W/out/soong/.intermediates/frameworks/base/libs/hwui/libhwui/android_arm64_armv8-a_shared/" 2>&1 | head -n 10 || true
echo "=== 4. CHECK MESA SOURCE & VENUS HEADERS ==="
ls -la "$W/device/lenovo/tb371fc/venus/" 2>&1 || true
ls -d /var/tmp/role47-01a293b9/* /root/* 2>/dev/null | head -n 30 || true
echo "=== 5. CHECK CHROOT /work MOUNT OR LOCK ==="
ls -la "$W/out/.lock" "$W/out/.build-lock" 2>&1 || true
