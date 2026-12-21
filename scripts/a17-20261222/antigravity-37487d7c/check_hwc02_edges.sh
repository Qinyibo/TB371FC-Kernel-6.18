#!/usr/bin/env bash
set -euo pipefail
cd /var/tmp/role47-01a293b9/ubuntu/work/external/drm_hwcomposer
echo "=== GenericCompositionPlanner.cpp lines 1-110 ==="
nl -ba compositor/GenericCompositionPlanner.cpp | sed -n '1,110p'
echo "=== HwcDisplay.cpp UseColorPipeline / InitHdrSupported / GetHdrCapabilities ==="
grep -n -C 8 -E 'UseColorPipeline|InitHdrSupported|GetHdrCapabilities|hdr_output' hwc/HwcDisplay.cpp | head -n 90
echo "=== CompositionPlanner.h LayersUseDifferentColorspaces ==="
grep -n -C 12 'LayersUseDifferentColorspaces' compositor/CompositionPlanner.h compositor/*.cpp 2>/dev/null || true
