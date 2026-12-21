#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check NALBitReader class / emulation prevention ==="
grep -rn -A 30 "NALBitReader::NALBitReader\|internalGetBits" "$W/frameworks/native" "$W/frameworks/av/media/stagefright" "$W/frameworks/av/media/module/foundation" 2>/dev/null | head -n 45 || true
echo "=== 2. Check ninja targets dry-run ==="
cd "$W"
PATH="$W/prebuilts/build-tools/path/linux-x86:$W/out/.path" "$W/prebuilts/build-tools/linux-x86/bin/ninja" -n -f out/combined-tb371fc.ninja \
  out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so \
  out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_common.so 2>&1 | tail -n 20 || true
echo "=== 3. Check ninja target for libextensioneffect / audio_aidl (dry run) ==="
PATH="$W/prebuilts/build-tools/path/linux-x86:$W/out/.path" "$W/prebuilts/build-tools/linux-x86/bin/ninja" -n -f out/combined-tb371fc.ninja \
  libextensioneffect 2>&1 | tail -n 20 || true
