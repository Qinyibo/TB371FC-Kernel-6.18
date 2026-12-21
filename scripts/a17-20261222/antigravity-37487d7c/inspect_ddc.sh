#!/bin/sh
cd /var/tmp/role47-01a293b9/ubuntu/work
echo '=== DisplayDeviceConfig initFromFile ==='
nl -ba frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java | sed -n '1645,1725p'
echo '=== DisplayDeviceConfig loadBrightnessMap ==='
grep -n -A 40 'private void loadBrightnessMap(' frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java
echo '=== DisplayDeviceConfig loadBrightnessRamps / default ==='
grep -n -A 25 'private void loadBrightnessDefault\|private void loadBrightnessRamps' frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java | head -n 45
echo '=== Check Android 17 SurfaceFlinger hdrCapabilities / hasHdr ==='
grep -rn 'getSupportedHdrTypes' frameworks/native/services/surfaceflinger/ | head -n 20
echo '=== Check existing vendor/etc/displayconfig in erofs / vendor ==='
ls -la out/target/product/tb371fc/vendor/etc/
