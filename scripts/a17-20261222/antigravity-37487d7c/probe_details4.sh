#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. kUuidNameTypeMap ==="
grep -rn -C 6 "kUuidNameTypeMap" "$W/hardware/interfaces/audio/aidl" "$W/system/media/audio" 2>/dev/null | head -n 40 || true
echo "=== 2. Check V4L2_CODEC2 DecodeComponent output/metadata/queue ==="
grep -n -C 5 -iE "HdrStatic|colorAspects|onOutputBufferDone|work->worklets|frame->|mPending" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 65 || true
echo "=== 3. Check StreamAlsaNonBlock.cpp format & channels ==="
nl -ba "$W/hardware/interfaces/audio/aidl/default/alsa/StreamAlsaNonBlock.cpp" | sed -n '1,120p'
echo "=== 4. Check libs/tonemap/tonemap.cpp full structure ==="
grep -n -E "^(float|void|bool|std::|class|struct|//)" "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 60 || true
echo "=== 5. Check out/target/product/tb371fc/vendor/etc & lib64/soundfx ==="
ls -la "$W/out/target/product/tb371fc/vendor/etc/audio_effects_config.xml" "$W/out/target/product/tb371fc/vendor/lib64/" 2>&1 | head -n 40 || true
echo "=== 6. Check device/lenovo/tb371fc/audio/Android.bp & device.mk audio/display ==="
grep -n -E "audio_effects|displayconfig|soundfx|PRODUCT_PACKAGES" "$W/device/lenovo/tb371fc/device.mk" | head -n 40 || true
echo "=== 7. Check frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp getSmpte2094 ==="
grep -rn -C 4 -iE "getSmpte2094|2094_40|2094_10|smpte2094|hdr10plus" "$W/frameworks/native/libs/renderengine" "$W/frameworks/native/services/surfaceflinger/CompositionEngine" 2>/dev/null | head -n 55 || true
echo "=== 8. Check external/v4l2_codec2/v4l2/V4L2Decoder.cpp HDR / input parsing ==="
grep -n -C 5 -iE "hdr|color|aspect|queue|nal|sps|sei|bitstream" "$W/external/v4l2_codec2/v4l2/V4L2Decoder.cpp" | head -n 45 || true
