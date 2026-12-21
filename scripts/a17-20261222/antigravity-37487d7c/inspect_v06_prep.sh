#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v06_prep.txt
{
echo "=== DecodeComponent.h mHdrStatic ==="
grep -n -C 15 'mHdrStatic' "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeComponent.h"
echo "=== DecodeComponent.cpp 275-300 ==="
sed -n '275,300p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeComponent.cpp 825-845 ==="
sed -n '825,845p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeComponent.cpp 560-575 & 1-15 ==="
sed -n '555,580p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== AudioPolicyService mSpatializer init ==="
grep -n -C 12 'mSpatializer =' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyService.cpp"
grep -n -C 12 'Spatializer::create' "$W/frameworks/av/services/audiopolicy/service/Spatializer.cpp" 2>/dev/null || true
echo "=== Spatializer.cpp prop/device check ==="
grep -n -C 8 -E 'spatializer|ro\.audio' "$W/frameworks/av/services/audiopolicy/service/Spatializer.cpp" | head -n 45 || true
echo "=== DeviceEffects attach check ==="
grep -n -C 12 'address' "$W/frameworks/av/services/audiopolicy/service/AudioPolicyEffects.cpp" | head -n 60
echo "=== build.prop ro.audio ==="
grep -rn 'ro\.audio' "$W/device/lenovo/tb371fc/" 2>/dev/null || true
echo "=== check v4l2 ninja path ==="
grep -n 'libv4l2_codec2_components.so' "$W/out/target/product/tb371fc/.installable_files" 2>/dev/null | head -n 10 || true
echo "=== check java/d8 in WSL ==="
ls -l "$W/prebuilts/jdk/jdk21/linux-x86/bin/java" "$W/prebuilts/jdk/jdk21/linux-x86/bin/javac" "$W/prebuilts/sdk/tools/linux/bin/d8" 2>/dev/null || true
echo "=== DONE_PREP ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
