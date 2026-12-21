#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/sf_hdr_impact.txt
{
echo "=== Hdr.aidl ==="
find "$W/hardware/interfaces/graphics/common/aidl" -name 'Hdr.aidl' -exec cat {} +
echo "=== HwcDisplay SetOutputType callers ==="
grep -rn "SetOutputType\|OutputType::" "$W/external/drm_hwcomposer/"
echo "=== HwcDisplay.cpp 225-260 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "225,260p"
echo "=== SurfaceFlinger DisplayColorProfile.cpp ==="
grep -n -C 5 -E "hasHDR10|hasHLG|Hdr::|mHdrCapabilities|hasHdr" "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/DisplayColorProfile.cpp" | head -n 90
echo "=== SurfaceFlinger Output.cpp HDR / pickColorMode / OutputDataspace ==="
grep -n -C 5 -E "getHdrCapabilities|hasHDR10|hasHLG|getHdrOutputType|HdrOutputType" "$W/frameworks/native/services/surfaceflinger/CompositionEngine/src/Output.cpp" | head -n 90
echo "=== SurfaceFlinger.cpp getHdrOutputType / setLayerPerFrameMetadata / 4825-4850 ==="
nl -ba "$W/frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp" | sed -n "4825,4855p"
grep -rn -n "hasHDR10PlusSupport\|hasHDR10Support\|hasHLGSupport" "$W/frameworks/native/services/surfaceflinger/" | head -n 40
echo "=== HwcDisplay.cpp InitWcgSupported (840-865) ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "840,865p"
echo "=== TB371FC hdr luminance in scratch or r6 ==="
grep -rn "0\.323" <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/*.patch 2>/dev/null || true
echo "=== check HWC02 live vendor path & props ==="
grep -rn -E "use_color_pipeline|persistent_hdr|external_hdr|hwc\.drm" /mnt/e/TB371FC-Repair-1219/hdr-bundle/ 2>/dev/null | head -n 25 || true
} > "$OUT" 2>&1
wc -l "$OUT"
