#!/bin/sh
cd /var/tmp/role47-01a293b9/ubuntu/work
echo '=== display_config_template.xml ==='
cat device/google/cuttlefish/tests/graphics/display/display_config_template.xml
echo '=== DisplayDeviceConfig initFromFile / nits / brightness ==='
grep -n 'screenBrightnessMap\|loadBrightnessMap\|getNitsFromBacklight\|mNits\|mBrightness\|displayBrightness' frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java | head -n 30
echo '=== DisplayDeviceConfig loadFromDir ==='
nl -ba frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java | sed -n '950,995p'
echo '=== HwcDisplay.cpp GetHdrCapabilities + InitHdrSupported ==='
nl -ba external/drm_hwcomposer/hwc/HwcDisplay.cpp | sed -n '880,910p;1148,1175p'
echo '=== Check HWC patches & sha in work/ ==='
sha256sum external/drm_hwcomposer/hwc/HwcDisplay.cpp external/drm_hwcomposer/compositor/CompositionPlanner.h external/drm_hwcomposer/compositor/GenericCompositionPlanner.cpp
echo '=== Check ninja binary & lock ==='
ls -la /var/tmp/role47-01a293b9/.build-lock /var/tmp/role47-01a293b9/graph.lock out/combined-tb371fc.ninja
echo '=== Check libui / SurfaceFlingerHdr ==='
grep -rn 'hasWideColorGamut\|getDesiredMaxLuminance\|getSupportedHdrTypes' frameworks/native/services/surfaceflinger/Display/DisplayDevice.cpp frameworks/native/services/surfaceflinger/DisplayHardware/DisplayIdentification.cpp 2>/dev/null | head -n 20 || true
