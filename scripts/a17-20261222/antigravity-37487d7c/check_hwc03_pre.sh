#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/hwc03_pre.txt
{
echo "=== PersistentHdrEnabled ==="
grep -rn -C 3 "PersistentHdrEnabled\|persistent_hdr" "$W/external/drm_hwcomposer/"
echo "=== DisplayColorProfile::getBestColorMode ==="
grep -n -A 45 "void DisplayColorProfile::getBestColorMode" "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/DisplayColorProfile.cpp"
echo "=== HwcDisplay.cpp 1146-1175 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1146,1175p"
echo "=== HwcDisplay.cpp 400-465 (check line offsets vs hwc-full) ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "435,450p"
echo "=== Check tonemap luminance 0.323 ==="
grep -rn "0\.323" "$W/frameworks/native/libs/tonemap/" 2>/dev/null || true
} > "$OUT" 2>&1
wc -l "$OUT"
