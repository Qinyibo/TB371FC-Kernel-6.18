#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/trace_2094_40.txt
{
echo "=== 1. C2AllocatorGralloc / GraphicBufferMapper / ui 2094_40 vs 2094_50 ==="
grep -rn -n -E '2094_40|2094_50|Smpte2094|SMPTE2094' \
  "$W/frameworks/native/libs/ui/" \
  "$W/frameworks/native/libs/gui/" \
  "$W/frameworks/native/libs/renderengine/" \
  "$W/frameworks/native/libs/tonemap/" \
  "$W/frameworks/native/services/surfaceflinger/" \
  "$W/frameworks/native/libs/nativewindow/" \
  2>/dev/null | head -n 120
echo "=== 2. libtonemap files ==="
ls -la "$W/frameworks/native/libs/tonemap/" "$W/frameworks/native/libs/tonemap/include/tonemap/" "$W/frameworks/native/libs/tonemap/tests/" 2>/dev/null || true
echo "=== 3. GraphicBuffer / BufferQueue / LayerState 2094 ==="
grep -rn -n -E 'smpte2094|hdr10plus|HDR10_PLUS|SMPTE2094' \
  "$W/frameworks/av/media/codec2/sfplugin/" \
  "$W/frameworks/native/libs/gui/" \
  "$W/frameworks/native/libs/ui/" \
  2>/dev/null | head -n 60
echo "=== 4. SurfaceFlinger / system libtonemap in out ==="
ls -la "$W/out/target/product/tb371fc/system/bin/surfaceflinger" "$W/out/target/product/tb371fc/system/lib64/libtonemap.so" 2>/dev/null || true
grep -E '^(libtonemap|surfaceflinger|librenderengine|libtonemap_test|com\.android\.hardware\.audio)$' "$W/out/target/product/tb371fc/all_modules.txt" 2>/dev/null || true
echo "=== 5. Check live system_a / media32 artifacts on /mnt/e ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-01a293b9-r4/ 2>/dev/null | head -n 30 || true
echo "=== 6. Check apexer / deapexer / avbtool / e2fsprogs in out/soong ==="
ls -la "$W/out/soong/host/linux-x86/bin/" 2>/dev/null | grep -iE 'apex|avb|debugfs|mke2fs|e2fs|sign' | head -n 25 || true
echo "=== 7. Check libaudioeffectaidlcommon / soundfx apex deps ==="
grep -rn -n 'effectCommonFile' "$W/hardware/interfaces/audio/aidl/default/" 2>/dev/null | head -n 15 || true
echo "=== TRACE_DONE ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
