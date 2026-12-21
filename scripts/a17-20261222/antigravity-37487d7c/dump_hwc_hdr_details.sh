#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/hwc_hdr_details.txt
{
echo "=== HwcDisplay.cpp 195-230 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "195,230p"
echo "=== HwcDisplay.cpp 380-415 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "380,415p"
echo "=== HwcDisplay.cpp 860-915 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "860,915p"
echo "=== HwcDisplay.cpp 1075-1120 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1075,1120p"
echo "=== HwcDisplay.cpp 1650-1675 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1650,1675p"
echo "=== HwcDisplay.cpp 1000-1045 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1000,1045p"
echo "=== SurfaceFlinger getHdrCapabilities / hdr10plus ==="
grep -rn -n -E "getHdrCapabilities|hdr10plus|hasHdr10PlusSupport|hasHdr10Support|hasHlgSupport" "$W/frameworks/native/services/surfaceflinger/" | head -n 45
echo "=== ui::Hdr definition ==="
grep -rn -A 10 "enum class Hdr" "$W/frameworks/native/libs/ui/" "$W/hardware/interfaces/graphics/common/aidl/" 2>/dev/null | head -n 40
echo "=== TB371FC displayconfig / luminance ==="
grep -rn -E "420|0\.323|hdr|luminance" "$W/device/lenovo/tb371fc/" 2>/dev/null | head -n 40
echo "=== shade47 scripts ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/shade47/ /mnt/e/TB371FC-Repair-1219/live-01a293b9-r4/shade47/native-build/ 2>/dev/null | head -n 60
} > "$OUT" 2>&1
wc -l "$OUT"
