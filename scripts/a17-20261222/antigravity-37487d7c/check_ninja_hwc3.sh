#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== combined-tb371fc.ninja ==="
cat "$W/out/combined-tb371fc.ninja"
echo "=== v08-jdsp-ninja args/log ==="
ls -la /var/tmp/v08-jdsp-ninja-37487d7c/ 2>&1 || true
echo "=== check hwc3 rule in shards (first match) ==="
grep -l "hwc3-service.drm/android_vendor_arm64_armv8-a/android.hardware.composer.hwc3-service.drm" "$W"/out/soong/build.tb371fc*.ninja || true
echo "=== check SystemUI rule in shards ==="
grep -l "SystemUI.apk" "$W"/out/soong/build.tb371fc.ninja "$W"/out/soong/build.tb371fc.phony.ninja || true
echo "=== exact install/unstripped path for hwc3 ==="
head -n 5 /dev/null
grep -m 3 "^build .*hwc3-service\.drm:" "$W"/out/soong/build.tb371fc.*.ninja || true
