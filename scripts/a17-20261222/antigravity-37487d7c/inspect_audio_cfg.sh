#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/audio_cfg_inspect.txt
{
echo "=== EffectMain.cpp ==="
cat "$W/hardware/interfaces/audio/aidl/default/EffectMain.cpp"
echo "=== EffectFactory.cpp ==="
sed -n '1,120p' "$W/hardware/interfaces/audio/aidl/default/EffectFactory.cpp"
echo "=== SpatializerSw.cpp UUID ==="
grep -n -C 8 -i 'uuid\|kDesc\|kEffectName' "$W/hardware/interfaces/audio/aidl/default/spatializer/SpatializerSw.cpp" | head -n 45
echo "=== audio_effects_config.xml in AOSP ==="
find "$W/hardware/interfaces/audio/aidl/default" -name '*effect*.xml' -exec head -n 80 {} +
echo "=== out/target/product/tb371fc/vendor ==="
ls -la "$W/out/target/product/tb371fc/" 2>/dev/null | head -n 30 || true
ls -la "$W/out/target/product/tb371fc/vendor/" 2>/dev/null | head -n 25 || true
ls -la "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/" 2>/dev/null | head -n 40 || true
echo "=== EffectConfig::findConfig / default ==="
grep -rn -C 12 'audio_effects_config' "$W/hardware/interfaces/audio/aidl/default/" "$W/frameworks/av/media/libeffects/" 2>/dev/null | head -n 60
echo "=== DONE_AUDIO ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
