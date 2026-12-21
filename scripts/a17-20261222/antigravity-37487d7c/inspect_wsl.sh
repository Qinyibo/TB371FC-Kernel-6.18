#!/bin/sh
cd /var/tmp/role47-01a293b9/ubuntu/work
echo '=== ColorUtil.h 180-320 ==='
nl -ba external/drm_hwcomposer/utils/ColorUtil.h | sed -n '180,320p'
echo '=== XSD ==='
ls frameworks/base/services/core/xsd/display-device-config/ 2>/dev/null || true
grep -rn 'screenBrightnessMap\|hdrBrightnessConfig\|sdrHdrRatioMap' frameworks/base/services/core/xsd/ 2>/dev/null | head -n 20 || true
echo '=== HwcDisplay.cpp 390-455 ==='
nl -ba external/drm_hwcomposer/hwc/HwcDisplay.cpp | sed -n '390,455p'
echo '=== HwcDisplay.cpp 20-40 / 100-140 / 260-290 ==='
nl -ba external/drm_hwcomposer/hwc/HwcDisplay.cpp | sed -n '190,216p;265,295p'
echo '=== CompositionPlanner.h 100-130 ==='
nl -ba external/drm_hwcomposer/compositor/CompositionPlanner.h | sed -n '100,130p'
echo '=== Sample displayconfig in device/ or frameworks/ ==='
find device/ frameworks/ -name 'display_*.xml' 2>/dev/null | head -n 10 || true
