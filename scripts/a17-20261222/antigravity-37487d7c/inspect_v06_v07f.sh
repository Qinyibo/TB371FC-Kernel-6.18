#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v06_v07_inspect4.txt
{
echo "=== itu_t_t35 / 0xb5 / 2094_40 in frameworks/av ==="
grep -rn -C 4 -E '0x[bB]5|0x003[cC]|setSmpte2094_40|HDR10_PLUS_INFO|hdr10_plus_info' "$W/frameworks/av/media/libstagefright/" "$W/frameworks/av/media/codec2/sfplugin/" "$W/frameworks/av/media/codec2/components/" 2>/dev/null | head -n 60
echo "=== 0xb5 / 2094_40 in frameworks/base ==="
grep -rn -C 4 -E 'HDR10_PLUS_INFO|2094_40|t35' "$W/frameworks/base/media/java/android/media/MediaFormat.java" 2>/dev/null | head -n 35
echo "=== CCodecBufferChannel.cpp 1705-1755 ==="
sed -n '1705,1755p' "$W/frameworks/av/media/codec2/sfplugin/CCodecBufferChannel.cpp"
echo "=== H264/HEVC NalParser header ==="
cat "$W/external/v4l2_codec2/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "=== audio apex build output ==="
ls -la "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/" 2>/dev/null || echo "NO_INTERM"
ls -la "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/android_common/" 2>/dev/null || true
find "$W/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/apex" -maxdepth 4 2>/dev/null | head -n 40 || true
echo "=== audio_effects.mk ==="
cat "$W/hardware/interfaces/audio/aidl/default/audio_effects.mk"
echo "=== check apex tools in ubuntu rootfs & out ==="
find "$W/out" -maxdepth 5 -name 'apexer' -o -name 'deapexer' -o -name 'debugfs_static' 2>/dev/null | head -n 20 || true
echo "=== DONE4 ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
