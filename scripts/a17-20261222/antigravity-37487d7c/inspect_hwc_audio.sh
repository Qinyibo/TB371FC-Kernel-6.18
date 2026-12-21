#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== V12E DIR ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v12e/
echo "=== V12E EROFS INFO ==="
/root/erofs-utils-1.8.3/dump/dump.erofs /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img 2>&1 | head -n 30
echo "=== ALL has_hdr_support_ / GetHdr / GetColorModes / ColorPipeline in drm_hwcomposer ==="
grep -rn -E "has_hdr_support|GetHdr|GetColorModes|GetPerFrameMetadata|SetColorMode|UseColorPipeline|GetHdrTypesOverride|GetDisplayCapabilities" "$W/external/drm_hwcomposer/"
echo "=== HwcDisplay.cpp 1140-1210 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1140,1210p"
echo "=== HwcDisplay.cpp 1760-1820 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1760,1820p"
echo "=== HwcDisplay.cpp 1925-1990 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplay.cpp" | sed -n "1925,1990p"
echo "=== DPFrequency SHCircularBuffer ==="
grep -rn -E "MAX_BLOCKSIZE|SHCircularBuffer|no space to write|mMaxBlockSize|kMaxBlockSize" "$W/frameworks/av/media/libeffects/dynamicsproc/"
echo "=== /var/tmp dirs ==="
ls -la /var/tmp/
