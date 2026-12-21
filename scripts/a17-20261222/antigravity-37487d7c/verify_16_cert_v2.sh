#!/bin/sh
set -eu
ROOT=/mnt/e/TB371FC-Repair-1219
SCR=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work

echo "=== 0. CHECK CHROOT PATHS ==="
ls -d "$CHROOT" "$W" "$W/build/make/target/product/security" 2>&1
cp "$SCR/live_cert.rsa" "$CHROOT/tmp/live_cert.rsa"

echo "=== 1. COMPARE CERT FINGERPRINT USING CHROOT OPENSSL/KEYTOOL ==="
chroot "$CHROOT" /bin/bash -c '
set -e
if command -v openssl >/dev/null 2>&1; then
  LIVE_FP=$(openssl pkcs7 -inform DER -in /tmp/live_cert.rsa -print_certs | openssl x509 -noout -fingerprint -sha256)
  echo "LIVE: $LIVE_FP"
  for pem in /work/build/make/target/product/security/*.x509.pem; do
    fp=$(openssl x509 -in "$pem" -noout -fingerprint -sha256)
    echo "$(basename "$pem"): $fp"
    if [ "$fp" = "$LIVE_FP" ]; then echo ">>> EXACT MATCH: $pem <<<"; fi
  done
else
  echo "NO OPENSSL IN CHROOT"
  which keytool || find /work/prebuilts/jdk -name keytool -o -name openssl 2>/dev/null | head -n 10
fi
'
rm -f "$CHROOT/tmp/live_cert.rsa"

echo "=== 2. SIGNING TOOLS & BUILD TARGETS ==="
ls -la "$W/out/host/linux-x86/framework/apksigner.jar" "$W/out/host/linux-x86/bin/zipalign" "$W/out/host/linux-x86/bin/aapt2" 2>&1 || true
ls -d "$W/prebuilts/jdk/"* 2>&1 || true
ls -la "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp" \
       "$W/frameworks/base/libs/hwui/FrameInfo.cpp" 2>&1 || true
ls -la "$W/out/soong/.intermediates/frameworks/base/libs/hwui/libhwui/android_arm64_armv8-a_shared/" 2>&1 | head -n 12 || true
ls -la "$W/out/soong/.intermediates/frameworks/native/services/surfaceflinger/surfaceflinger/" 2>&1 | head -n 10 || true

echo "=== 3. CHECK V08 & VENUS/MESA ==="
ls -la "$ROOT/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/"
cat "$ROOT/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/SHA256SUMS"
ls -la "$W/device/lenovo/tb371fc/venus/" 2>&1 || true
ls -la "$W/out/.lock" "$W/out/.build-lock" 2>&1 || true
