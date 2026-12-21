#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v06_v07_inspect2.txt
{
echo "=== C2SoftHevcDec dynamic HDR ==="
grep -rn -C 12 -E 'HdrDynamic|2094_40|getHdrDynamic|readSei' "$W/frameworks/av/media/codec2/components/hevc/" | head -n 90
echo "=== CCodec.cpp 3260-3336 ==="
sed -n '3260,3336p' "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp"
echo "=== renderengine 2094/smpte/agtm ==="
grep -rn -E '2094|Smpte2094|smpte2094|agtm|AGTM' "$W/frameworks/native/libs/renderengine/skia/" "$W/frameworks/native/services/surfaceflinger/" 2>/dev/null | head -n 35
echo "=== tonemap.cpp check ==="
grep -n -E 'maxLuminance|contentMax|displayMax|Hdr|HDR' "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 30
echo "=== libv4l2_codec2_components Android.bp ==="
cat "$W/external/v4l2_codec2/components/Android.bp"
echo "=== DecodeComponent.cpp 640-675 ==="
sed -n '640,675p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== EffectImpl.cpp effectProcessImpl ==="
grep -n -C 18 'effectProcessImpl' "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp" | head -n 50
echo "=== libspatializersw / libdynamicsprocessingaidl Android.bp ==="
grep -rn -A 25 -E 'name: "lib(spatializersw|dynamicsprocessingaidl)"' "$W/hardware/interfaces/audio/aidl/default/" "$W/frameworks/av/media/libeffects/" 2>/dev/null | head -n 70
echo "=== device/vendor tb371fc audio apex refs ==="
grep -rn 'com.android.hardware.audio' "$W/device/lenovo" "$W/vendor/lenovo" 2>/dev/null | head -n 20 || true
ls -la "$W/vendor/lenovo/tb371fc/" 2>/dev/null || true
find "$W/out" -maxdepth 6 -name 'com.android.hardware.audio*.apex' 2>/dev/null | head -n 10 || true
ls -la "$W/out/target/product/tb371fc/obj/" 2>/dev/null | head -n 20 || true
echo "=== com.android.hardware.audio manifest.json ==="
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/manifest.json"
echo "=== DONE2 ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
