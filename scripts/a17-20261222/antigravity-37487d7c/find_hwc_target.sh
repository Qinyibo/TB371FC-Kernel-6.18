#!/bin/sh
set -eu
echo "=== hwc02 build.log ==="
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/hwc02/build.log | head -n 45
echo "=== actual composer.hwc3-service.drm intermediate in out/ ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm 2>&1 || true
find /var/tmp/role47-01a293b9/ubuntu/work/out/soong/.intermediates/external/drm_hwcomposer -maxdepth 4 -name 'android.hardware.composer.hwc3-service.drm' 2>/dev/null | head -n 20
echo "=== ninja files in out/ ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/out/*.ninja /var/tmp/role47-01a293b9/ubuntu/work/out/soong/build.tb371fc*.ninja 2>&1 | head -n 25
echo "=== ninja targets matching hwc3-service.drm ==="
grep -rn "^build .*android\.hardware\.composer\.hwc3-service\.drm:" /var/tmp/role47-01a293b9/ubuntu/work/out/combined-tb371fc.ninja /var/tmp/role47-01a293b9/ubuntu/work/out/build-tb371fc*.ninja /var/tmp/role47-01a293b9/ubuntu/work/out/soong/build.tb371fc.ninja 2>/dev/null | head -n 20 || true
echo "=== check existing out/soong .intermediates for SystemUI ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/out/target/product/tb371fc/system_ext/priv-app/SystemUI/SystemUI.apk 2>&1 || true
