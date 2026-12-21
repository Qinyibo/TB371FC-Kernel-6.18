#!/bin/sh
set -eu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== HwcDisplayConfigs.cpp 118-142 ==="
nl -ba "$W/external/drm_hwcomposer/hwc/HwcDisplayConfigs.cpp" | sed -n '118,142p'
echo "=== hwc04 patch repr ==="
python3 -c "p='$S/hwc04-internal-hdr-modes.patch'; print(repr(open(p).read()))"
