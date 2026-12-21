#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/hwc_hdr_info.txt
{
echo "=== grep has_hdr_support / InitHdr / GetHdr / UseColorPipeline / GetColorModes / GetPerFrameMetadata ==="
grep -rn -E "has_hdr_support|InitHdr|GetHdrCapabilities|UseColorPipeline|GetColorModes|GetPerFrameMetadata|GetHdrTypesOverride" "$W/external/drm_hwcomposer/hwc/" "$W/external/drm_hwcomposer/hwc3/" "$W/external/drm_hwcomposer/compositor/" "$W/external/drm_hwcomposer/backend/"
echo "=== HwcDisplay.cpp 1120-1240 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1120,1240p"
echo "=== HwcDisplay.cpp 1500-1565 (search InitHdr / SetColorMode) ==="
grep -rn -n "SetColorMode\|GetRenderIntents\|GetDataspaceSaturationMatrix\|kHdr10Plus\|HDR10_PLUS\|DisplayType::kInternal" "$W/external/drm_hwcomposer/hwc/" "$W/external/drm_hwcomposer/hwc3/"
echo "=== ComposerClient.cpp 595-645 ==="
nl -ba "$W/external/drm_hwcomposer/hwc3/ComposerClient.cpp" | sed -n "595,645p"
echo "=== HwcDisplay.cpp 1760-1820 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1760,1820p"
echo "=== HwcDisplay.cpp 1920-1985 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1920,1985p"
echo "=== Check DisplayType / IsInternal on DrmConnector ==="
grep -rn -n "IsInternal" "$W/external/drm_hwcomposer/drm/" "$W/external/drm_hwcomposer/hwc/"
echo "=== Check ui::Hdr enum ==="
grep -n -A 15 "enum class Hdr" "$W/frameworks/native/libs/ui/include/ui/GraphicTypes.h" || true
grep -rn -n "enum class Hdr" "$W/hardware/interfaces/graphics/" 2>/dev/null | head -n 10 || true
echo "=== Check DPFrequency.cpp buffer allocation ==="
nl -ba "$W/frameworks/av/media/libeffects/dynamicsproc/dsp/DPFrequency.cpp" | sed -n "1,90p;130,180p"
} > "$OUT" 2>&1
echo "WROTE $OUT lines=$(wc -l < "$OUT")"
