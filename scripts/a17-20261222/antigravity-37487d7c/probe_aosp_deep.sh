#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== SOUNDFX SEARCH PATHS IN AIDL AUDIO ==="
grep -rn -C 3 "soundfx" "$W/hardware/interfaces/audio/aidl" "$W/frameworks/av/media/libaudiohal" 2>/dev/null | head -n 60 || true
echo "=== AUDIO APEX BUILD CONFIG ==="
cat "$W/device/lenovo/tb371fc/audio/audio.mk" 2>/dev/null || true
echo "--- tb371fc/audio/Android.bp ---"
cat "$W/device/lenovo/tb371fc/audio/Android.bp" 2>/dev/null || true
echo "--- tb371fc/venus/media_codecs_c2.xml ---"
cat "$W/device/lenovo/tb371fc/venus/media_codecs_c2.xml" 2>/dev/null || true
echo "--- device.mk audio/hdr/apex refs ---"
grep -n -iE "audio|soundfx|effect|hdr|codec|displayconfig|spatial|apex" "$W/device/lenovo/tb371fc/device.mk" || true
echo "=== CHECK TONEMAP.CPP FOR HDR10+ / 2094 / SMPTE ==="
grep -n -iE "2094|hdr10|plus|dynamic|st2094|cta|smpte|bt2020|pq|hlg" "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 60 || true
echo "=== CHECK V4L2_CODEC2 FOR HDR STATIC/DYNAMIC ==="
grep -rn -iE "HdrStatic|HdrDynamic|ColorAspects|HDR10|2094|SEI" "$W/external/v4l2_codec2" 2>/dev/null | head -n 45 || true
echo "=== CHECK RENDERENGINE FOR HDR10+ / DYNAMIC ==="
grep -rn -iE "2094|hdr10plus|smpte2094|HdrDynamic|dynamicMetadata" "$W/frameworks/native/libs/renderengine" 2>/dev/null | head -n 30 || true
echo "=== CHECK HARDWARE/INTERFACES/AUDIO/AIDL/DEFAULT/APEX ==="
ls -la "$W/hardware/interfaces/audio/aidl/default/apex" 2>/dev/null || true
cat "$W/hardware/interfaces/audio/aidl/default/apex/Android.bp" 2>/dev/null | head -n 60 || true
