#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v06_v07_inspect.txt
{
echo "=== DecodeInterface.cpp 320-375 ==="
sed -n '320,375p' "$W/external/v4l2_codec2/components/DecodeInterface.cpp"
echo "=== DecodeInterface.cpp includes ==="
sed -n '1,30p' "$W/external/v4l2_codec2/components/DecodeInterface.cpp"
echo "=== DecodeComponent.cpp includes ==="
sed -n '1,45p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeComponent.cpp 515-565 (note: check reset/flush too) ==="
grep -n -C 3 'mHdrStatic' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== Codec2InfoBuilder hdr ==="
grep -ni -C 8 -E 'hdr10|hdrplus|hdr_dynamic|OUTPUT_HDR_DYNAMIC|Main10HDR' "$W/frameworks/av/media/codec2/sfplugin/Codec2InfoBuilder.cpp" | head -n 90
echo "=== CCodec HDR_DYNAMIC / 2094 ==="
grep -ni -C 5 -E 'HDR_DYNAMIC|2094|hdr10_plus|HDR10Plus|C2StreamHdrDynamicMetadataInfo|KEY_HDR10_PLUS_INFO' "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp" | head -n 100
echo "=== C2AllocatorGralloc 2094 ==="
grep -ni -C 6 '2094' "$W/frameworks/av/media/codec2/vndk/C2AllocatorGralloc.cpp" | head -n 45
echo "=== C2Config HdrDynamicMetadataInfo ==="
grep -rn -C 8 'C2HdrDynamicMetadataStruct' "$W/frameworks/av/media/codec2/core/include/" "$W/frameworks/av/media/codec2/hidl/" 2>/dev/null | head -n 50
echo "=== tonemap 2094/dynamic/agtm ==="
grep -ni -C 3 -E '2094|agtm|dynamic|smpte|hdr10plus' "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 45
echo "=== com.android.hardware.audio APEX files ==="
ls -la "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/"
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/Android.bp"
echo "=== audio apex file_contexts ==="
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/file_contexts" 2>/dev/null || true
echo "=== audio effect defaults Android.bp ==="
grep -n -C 15 -E 'aidlaudioeffectservice_defaults|libspatializersw' "$W/hardware/interfaces/audio/aidl/default/Android.bp" | head -n 90
echo "=== EffectImpl.cpp process/command ==="
sed -n '165,245p' "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp"
echo "=== tools check (apexer/deapexer/debugfs/ffmpeg) ==="
ls -l "$W/out/host/linux-x86/bin/apexer" "$W/out/host/linux-x86/bin/deapexer" "$W/out/host/linux-x86/bin/debugfs_static" "$W/out/host/linux-x86/bin/avbtool" "$W/out/host/linux-x86/bin/signapk" 2>/dev/null || true
ls -l "$W/out/target/product/tb371fc/vendor/apex/" 2>/dev/null || true
find "$W/out/soong/.intermediates/hardware/interfaces/audio" -maxdepth 4 -name '*.apex' 2>/dev/null | head -n 20 || true
which debugfs e2fsck mke2fs avbtool ffmpeg python3 2>/dev/null || true
echo "=== DONE ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
