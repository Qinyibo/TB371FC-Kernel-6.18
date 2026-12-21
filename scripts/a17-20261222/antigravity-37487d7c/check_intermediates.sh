#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check intermediates for audio effect & v4l2_codec2 ==="
ls -d "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/extension/"* 2>/dev/null || true
ls -d "$W/out/soong/.intermediates/external/v4l2_codec2/"*/* 2>/dev/null || true
ls -d "$W/out/soong/.intermediates/device/lenovo/tb371fc/venus/"* 2>/dev/null || true
echo "=== 2. Check combined-tb371fc.ninja size & prebuilt ninja flags ==="
ls -lh "$W/out/combined-tb371fc.ninja" "$W/out/soong/build.tb371fc.ninja" 2>/dev/null || true
echo "=== 3. Check if libv4l2_codec2_components / common are built as shared or static ==="
cat "$W/external/v4l2_codec2/common/Android.bp"
echo "--- components/Android.bp ---"
cat "$W/external/v4l2_codec2/components/Android.bp"
echo "=== 4. Check C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO & SMPTE2094_40 spec ==="
grep -rn -C 5 "SMPTE2094_40\|MetadataType_Smpte2094_40" "$W/hardware/interfaces/graphics" 2>/dev/null | head -n 30 || true
echo "=== 5. Check NALBitReader in common/NalParser.h ==="
cat "$W/external/v4l2_codec2/common/include/v4l2_codec2/common/NalParser.h"
echo "=== 6. Check libextensioneffect / audio_effects_defaults in audio/aidl/default/Android.bp ==="
grep -n -C 15 "aidlaudioeffectservice_defaults" "$W/hardware/interfaces/audio/aidl/default/Android.bp" | head -n 45 || true
echo "=== 7. Check vendor/lib64/hw/ & out/target/product/tb371fc/vendor/bin/hw/ ==="
ls -la "$W/out/target/product/tb371fc/vendor/bin/hw/" 2>/dev/null || true
