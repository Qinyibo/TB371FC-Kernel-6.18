#!/bin/sh
set -eu
APK=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/sysui-joint/SystemUI-joint.apk
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== APK zip & cert check ==="
AAPT2=$(find "$W/out/host/linux-x86" "$W/prebuilts/sdk" -name aapt2 2>/dev/null | head -n 1 || true)
echo "AAPT2=$AAPT2"
if [ -n "$AAPT2" ]; then
    "$AAPT2" dump badging "$APK" | head -n 20
    "$AAPT2" dump resources "$APK" | grep -c "resource 0x" || true
fi
python3 - "$APK" <<'PY'
import zipfile, hashlib, sys
with zipfile.ZipFile(sys.argv[1]) as z:
    print('entries=', len(z.infolist()), 'arsc_size=', z.getinfo('resources.arsc').file_size, 'arsc_comp=', z.getinfo('resources.arsc').compress_type)
    print('dex_files=', [i.filename for i in z.infolist() if i.filename.endswith('.dex')])
PY
# Also compare against S03's SystemUI.apk cert using apksigner if available
APKSIGNER=$(find "$W/out/host/linux-x86" "$W/prebuilts/sdk" -name apksigner.jar 2>/dev/null | head -n 1 || true)
echo "APKSIGNER=$APKSIGNER"
if [ -n "$APKSIGNER" ]; then
    JAVA="$W/prebuilts/jdk/jdk21/linux-x86/bin/java"
    "$JAVA" -jar "$APKSIGNER" verify --print-certs --verbose "$APK" 2>&1 | head -n 30
fi
# Find apk-aligned.json for reference
find /mnt/e/TB371FC-Repair-1219 -maxdepth 5 -name "apk-aligned.json" 2>/dev/null | head -n 5 || true
