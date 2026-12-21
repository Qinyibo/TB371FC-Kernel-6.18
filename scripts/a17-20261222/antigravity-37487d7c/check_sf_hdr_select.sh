#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/sf_hdr_select.txt
{
echo "=== hasLegacyHdrSupport callers ==="
grep -rn "hasLegacyHdrSupport" "$W/frameworks/native/services/surfaceflinger/"
echo "=== isDataspaceSupported callers ==="
grep -rn "isDataspaceSupported" "$W/frameworks/native/services/surfaceflinger/"
echo "=== DisplayDevice::isHdr / getBestColorMode / getDataspace ==="
grep -rn -n -C 5 "BT2020_PQ\|BT2020_ITU_PQ\|HdrCapabilities" "$W/frameworks/native/services/surfaceflinger/DisplayDevice.cpp" "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/Output.cpp" | head -n 120
echo "=== SurfaceFlinger.cpp setActiveColorMode / getBestColorMode ==="
grep -rn -n -C 12 "getBestColorMode" "$W/frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp" "$W/frameworks/native/services/surfaceflinger/DisplayDevice.cpp" | head -n 80
echo "=== Check Display.java / DisplayInfo.java HDR types ==="
grep -rn -n -C 6 "getSupportedHdrTypes\|HDR_TYPE_HDR10" "$W/frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp" | head -n 45
} > "$OUT" 2>&1
wc -l "$OUT"
