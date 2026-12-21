#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/audio_apex_origin.txt
{
echo "=== grep tb371fc audio service ==="
grep -rn 'service-aidl\.tb371fc\|com\.android\.hardware\.key\|apexkey' "$W/device/lenovo/tb371fc/" "$W/vendor/lenovo/tb371fc/" 2>/dev/null | head -n 40 || true
echo "=== find apexkey ==="
ls -la "$W/hardware/interfaces/apexkey/" 2>/dev/null || true
find "$W/hardware/interfaces" -maxdepth 4 -name 'com.android.hardware.*' 2>/dev/null | head -n 20 || true
echo "=== check apexer/deapexer/debugfs/avbtool in prebuilts or system ==="
find "$W/system/apex" "$W/prebuilts" -maxdepth 4 \( -name 'apexer*' -o -name 'deapexer*' -o -name 'avbtool*' \) 2>/dev/null | head -n 20 || true
echo "=== check out/soong host tools ==="
ls -la "$W/out/soong/" 2>/dev/null | head -n 30 || true
echo "=== check out/soong/build.tb371fc.ninja apex modules (quick grep apexer) ==="
ls -la "$W/out/host/linux-x86/bin/" 2>/dev/null | head -n 40 || true
echo "=== check vendor/lenovo/tb371fc/Android.bp ==="
grep -n -C 8 'audio' "$W/vendor/lenovo/tb371fc/Android.bp" 2>/dev/null | head -n 30 || true
echo "=== check out/target/product/tb371fc/vendor/lib64 ==="
ls -la "$W/out/target/product/tb371fc/vendor/lib64/" 2>/dev/null | head -n 25 || true
echo "=== DONE_ORIGIN ==="
} > "$OUT" 2>&1
echo "WROTE $OUT ($(wc -l < "$OUT") lines)"
