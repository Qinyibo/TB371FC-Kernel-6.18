#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v06_v07_inspect3.txt
{
echo "=== C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO usages ==="
grep -rn -C 12 'C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO' "$W/frameworks/av/media/codec2/" "$W/external/v4l2_codec2/" 2>/dev/null | head -n 90
echo "=== HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40 usages ==="
grep -rn -C 6 'HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40' "$W/frameworks/av/media/codec2/" 2>/dev/null | head -n 90
echo "=== C2SoftHevcDec / Hdr10Plus in components ==="
grep -rn -C 6 'Hdr10Plus\|DynamicMetadata\|2094' "$W/frameworks/av/media/codec2/components/" 2>/dev/null | head -n 60
echo "=== aidlaudioeffectservice_defaults full ==="
sed -n '383,425p' "$W/hardware/interfaces/audio/aidl/default/Android.bp"
echo "=== device/lenovo/tb371fc/audio ==="
ls -la "$W/device/lenovo/tb371fc/audio/"
cat "$W/device/lenovo/tb371fc/audio/audio.mk"
echo "=== vendor apex / libv4l2 in all_modules ==="
grep -E '^(com\.android\.hardware\.audio|libv4l2_codec2_components|libspatializersw)$' "$W/out/target/product/tb371fc/all_modules.txt" 2>/dev/null || true
echo "=== CCodec.cpp HDR10Plus / DynamicMetadata mapping ==="
grep -rn -C 8 'KEY_HDR10_PLUS_INFO\|hdr10-plus-info' "$W/frameworks/av/media/codec2/sfplugin/" 2>/dev/null | head -n 70
echo "=== DONE3 ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
