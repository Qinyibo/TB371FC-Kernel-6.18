#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== TMP v05 ==="
ls -ld /var/tmp/v05.* 2>/dev/null || echo "NO_V05_TMP"
echo "=== v4l2_codec2 sha256 ==="
(cd "$W" && sha256sum external/v4l2_codec2/components/DecodeComponent.cpp external/v4l2_codec2/components/DecodeInterface.cpp external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h)
echo "=== DecodeComponent readHdrSei ==="
grep -n -E 'readSei|readHdr|HDR_STATIC|HDR_DYNAMIC|configUpdate|nalType|nal_type' "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 60
echo "=== DecodeComponent lines 40-100 ==="
sed -n '40,105p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeComponent lines 515-565 ==="
sed -n '515,565p' "$W/external/v4l2_codec2/components/DecodeComponent.cpp"
echo "=== DecodeInterface HDR ==="
grep -n -C 6 -i 'hdr' "$W/external/v4l2_codec2/components/DecodeInterface.cpp" "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h" | head -n 80
echo "=== Codec2InfoBuilder HDR_DYNAMIC ==="
grep -n -C 12 -E 'HDR_DYNAMIC|Main10HDRPlus|OUTPUT_HDR_DYNAMIC' "$W/frameworks/av/media/codec2/sfplugin/Codec2InfoBuilder.cpp" | head -n 60
echo "=== CCodec HDR_DYNAMIC / 2094 ==="
grep -n -C 4 -E 'HDR_DYNAMIC|2094_40|HDR10_PLUS|dynamicMeta' "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" | head -n 80
echo "=== tonemap 2094 ==="
grep -n -E '2094|hdr10|dynamic|agtm|smpte|SMPTE|cta861' "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 40
echo "=== audio apex & tools ==="
ls -l "$W/out/target/product/tb371fc/vendor/apex/com.android.hardware.audio.apex" 2>/dev/null || echo "NO_OUT_APEX"
ls -l "$W/out/host/linux-x86/bin/apexer" "$W/out/host/linux-x86/bin/deapexer" "$W/out/host/linux-x86/bin/debugfs_static" "$W/out/host/linux-x86/bin/avbtool" 2>/dev/null || true
grep -rn 'name: "com.android.hardware.audio"' "$W/device" "$W/hardware/interfaces/audio" 2>/dev/null | head -n 10 || true
echo "=== v4l2_codec2 lib in out ==="
ls -l "$W/out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so" 2>/dev/null || echo "NO_V4L2_SO"
echo "=== inspect_done ==="
