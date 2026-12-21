#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check all_modules.txt for audio effect & v4l2_codec2 ==="
grep -E "^(libextensioneffect|libdynamicsprocessingaidl|libspatializersw|libaudio_aidl_conversion_common_ndk|libv4l2_codec2_components|libv4l2_codec2_common|libv4l2_codec2_v4l2|tb371fc_codec2_venus|com\.android\.hardware\.audio)$" "$W/out/target/product/tb371fc/all_modules.txt" || true
echo "=== 2. Check target vendor/lib64 files on live ninja / build.tb371fc.ninja ==="
grep -m 5 "android\.hardware\.audio\.effect" "$W/out/soong/build.tb371fc.ninja" || true
echo "=== 3. Check EffectImpl.cpp header / constructor & vendor/etc/audio_effects_config.xml ==="
ls -la "$W/vendor/lenovo/tb371fc" 2>/dev/null || true
echo "=== 4. Check existing vendor_a libs in live-1221-01a2965a-r6 (mount? No, check pack or live tablet!) ==="
ls -la /var/tmp/role47-01a293b9/ubuntu/work/out/target/product/tb371fc/vendor/lib64/ | head -n 5
echo "=== 5. Check C2SoftHevcDec / Codec2InfoBuilder / frameworks/av for ST 2094-40 payload layout ==="
grep -rn -C 4 "smpte2094\|Hdr10Plus\|2094_40\|0x003c" "$W/frameworks/av/media/libstagefright" "$W/frameworks/av/media/codec2/sfplugin" 2>/dev/null | head -n 45 || true
echo "=== 6. Check NALBitReader in frameworks/av ==="
grep -rn -A 25 "class NALBitReader" "$W/frameworks/av" 2>/dev/null | head -n 35 || true
