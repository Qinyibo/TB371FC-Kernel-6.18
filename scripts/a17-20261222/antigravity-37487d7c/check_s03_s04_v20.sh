#!/bin/sh
set -eu
set -o pipefail
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
V4=$W/external/v4l2_codec2
OUT_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v20-codec2
mkdir -p "$OUT_PATCH"

echo "=== CHECK V4L2Encoder.cpp CLEAN VS HDR10P PATCH & BUILD TARGET ==="
ls -la <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/*hdr10p*.sh | head -n 10
echo "--- V4L2Encoder.cpp 1040-1065 & 375-395 ---"
sed -n '375,398p' "$V4/v4l2/V4L2Encoder.cpp"
echo "---"
sed -n '1040,1065p' "$V4/v4l2/V4L2Encoder.cpp"
echo "--- check surfaceflinger & libhwui ninja rules ---"
grep -m 2 'build out/soong/.intermediates/frameworks/native/services/surfaceflinger/surfaceflinger/android_arm64_armv8-a/surfaceflinger:' "$W/out/soong/build.tb371fc.ninja" | cut -c1-140 || true
grep -m 2 'build out/soong/.intermediates/frameworks/base/libs/hwui/libhwui/android_arm64_armv8-a_shared/libhwui.so:' "$W/out/soong/build.tb371fc.ninja" | cut -c1-140 || true
grep -m 2 'build out/soong/.intermediates/frameworks/native/services/surfaceflinger/CompositionEngine/tests/libcompositionengine_test' "$W/out/soong/build.tb371fc.ninja" | cut -c1-140 || true
grep -oE 'out/soong/\.intermediates/frameworks/native/services/surfaceflinger/CompositionEngine/tests/[^ :]+' "$W/out/soong/build.tb371fc.ninja" | grep -v '\.o$' | sort -u | head -n 10 || true
echo "--- check build scripts used for s01/s02 ---"
ls -la <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/*build*.sh <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/*sys*.sh
