#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== DecodeComponent 515-565 ==="
sed -n '515,565p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeInterface mHdrStatic ==="
grep -n -C 12 'HdrStatic' "$W/external/v4l2_codec2/components/DecodeInterface.cpp"
echo "=== Codec2InfoBuilder hdr ==="
grep -ni -C 6 'hdr' "$W/frameworks/av/media/codec2/sfplugin/Codec2InfoBuilder.cpp" | head -n 65
echo "=== CCodec hdr/2094 ==="
grep -ni -C 4 -E 'HDR_DYNAMIC|2094|hdr10_plus|HDR10Plus|C2StreamHdrDynamicMetadataInfo' "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" | head -n 65
echo "=== C2AllocatorGralloc 2094 ==="
grep -ni -C 5 '2094' "$W/frameworks/av/media/codec2/vndk/C2AllocatorGralloc.cpp" | head -n 35
echo "=== tonemap 2094/agtm/dynamic ==="
grep -ni -C 2 -E '2094|agtm|dynamic|smpte|hdr10plus' "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 35
echo "=== com.android.hardware.audio/Android.bp ==="
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/Android.bp"
echo "=== EffectImpl process/reset ==="
grep -n -C 10 'STATUS_NOT_ENOUGH_DATA\|resetBuffer' "$W/hardware/interfaces/audio/aidl/default/include/core-impl/EffectImpl.h" "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp" 2>/dev/null || find "$W/hardware/interfaces/audio/aidl" -name 'EffectImpl.*'
echo "=== apexer/deapexer/debugfs/avbtool in prebuilts/out ==="
ls -l "$W/out/host/linux-x86/bin/apexer" "$W/out/host/linux-x86/bin/deapexer" "$W/out/host/linux-x86/bin/debugfs_static" "$W/out/host/linux-x86/bin/avbtool" 2>/dev/null || true
ls -l "$W/prebuilts/sdk/tools/linux/bin/"* 2>/dev/null | head -n 20 || true
which apexer deapexer debugfs avbtool 2>/dev/null || true
echo "=== inspect_b_done ==="
