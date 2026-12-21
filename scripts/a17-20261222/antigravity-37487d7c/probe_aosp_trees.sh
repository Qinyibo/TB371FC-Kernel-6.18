#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== DEVICE/LENOVO/TB371FC ==="
ls -la "$W/device/lenovo/tb371fc"
echo "=== TB371FC AUDIO / VENUS / DISPLAY ==="
ls -la "$W/device/lenovo/tb371fc/audio" "$W/device/lenovo/tb371fc/venus" 2>/dev/null || true
echo "=== EXTERNAL V4L2_CODEC2 / MINIGBM ==="
ls -la "$W/external/v4l2_codec2" "$W/external/minigbm" 2>/dev/null || true
echo "=== HDR10+ IN V4L2_CODEC2 ==="
grep -rn -iE "HdrDynamic|HDR10Plus|2094|hdr10_plus" "$W/external/v4l2_codec2" 2>/dev/null | head -n 30 || echo "NONE_IN_V4L2_CODEC2"
echo "=== HDR10+ IN TONEMAP / RENDERENGINE / DHRM ==="
grep -rn -iE "HDR10_PLUS|2094|smpte2094|hdr10Plus|DynamicMetadata" "$W/frameworks/native/libs/tonemap" "$W/external/drm_hwcomposer" 2>/dev/null | head -n 40 || true
echo "=== HWC3 / EFFECT CONFIG / SOUNDFX SEARCH PATHS ==="
grep -rn -E "soundfx|audio_effects_config" "$W/hardware/interfaces/audio/aidl/default" "$W/frameworks/av/media/libeffects" 2>/dev/null | head -n 35 || true
echo "=== EFFECT FACTORY IN AIDL ==="
ls -la "$W/hardware/interfaces/audio/aidl/default" "$W/hardware/interfaces/audio/effect/all-versions/default" 2>/dev/null || true
echo "=== OUT/TARGET/PRODUCT/TB371FC ==="
ls -la "$W/out/target/product/tb371fc" "$W/out/target/product/tb371fc/vendor/etc" "$W/out/target/product/tb371fc/apex" 2>/dev/null | head -n 60 || true
echo "=== EXISTING COM.ANDROID.HARDWARE.AUDIO ==="
find "$W/out/target/product/tb371fc" -maxdepth 4 -iname "*audio*.apex*" -o -iname "*soundfx*" 2>/dev/null | head -n 20 || true
echo "=== CHECK BUILT VENDOR/SYSTEM IN OUT ==="
ls -lh "$W/out/target/product/tb371fc/"*.img 2>/dev/null || true
