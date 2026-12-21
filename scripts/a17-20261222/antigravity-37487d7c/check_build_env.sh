#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check libextensioneffect / libdynamicsprocessingaidl rules in ninja ==="
grep -n "libextensioneffect\.so" "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | head -n 10 || true
echo "--- ExtensionEffect.cpp.o rule ---"
grep -n -A 4 "ExtensionEffect\.cpp" "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | head -n 20 || true
echo "=== 2. Check existing libextensioneffect in out ==="
find "$W/out" -name "libextensioneffect.so" 2>/dev/null | head -n 10 || true
echo "=== 3. Check EffectImpl.cpp command() & commandImpl() ==="
grep -n -C 8 "commandImpl\|resetBuffer" "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp" | head -n 45 || true
echo "=== 4. Check vendor_a contents of /vendor/lib64/ & /vendor/etc/audio_effects_config.xml ==="
ls -la "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default" 2>/dev/null | head -n 20 || true
echo "=== 5. Check clang prebuilt ==="
ls -d "$W/prebuilts/clang/host/linux-x86/clang-"* 2>/dev/null | tail -n 5 || true
echo "=== 6. Check if libv4l2_codec2_common & components are in combined-tb371fc.ninja ==="
grep -n "android\.hardware\.media\.c2-default-service\|libv4l2_codec2_common\.so\|libv4l2_codec2_components\.so" "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | head -n 15 || true
echo "=== 7. Check aidl_conversion / libaudio_aidl_conversion_common_ndk in out ==="
find "$W/out/soong/.intermediates" -maxdepth 6 \( -name "libaudio_aidl_conversion_common_ndk.a" -o -name "libaudio_aidl_conversion_common_ndk.so" -o -name "android.hardware.audio.effect-V*-ndk.so" \) 2>/dev/null | head -n 20 || true
