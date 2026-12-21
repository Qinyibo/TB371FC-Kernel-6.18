#!/bin/sh
set -eu
ROOT=/mnt/e/TB371FC-Repair-1219
P16=$ROOT/live-1221-fc-r5/perf
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
V08=$ROOT/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay

mkdir -p "$OUT"
rm -f "$OUT/aligned.apk" "$OUT/TB371FCFramework.apk" "$OUT/live.apk"

modprobe erofs || true
TMP=$(mktemp -d /var/tmp/v09apk.XXXXXX)
trap 'cd /; umount "$TMP/v" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V08" "$TMP/v"
cp "$TMP/v/overlay/TB371FCFramework.apk" "$OUT/live.apk"
ls -laZ "$TMP/v/overlay/TB371FCFramework.apk"
echo "=== LIVE ZIP STRUCTURE ==="
python3 - "$OUT/live.apk" "$P16/16-candidate-unsigned.apk" <<'PY'
import sys, zipfile
for p in sys.argv[1:]:
    with zipfile.ZipFile(p) as z:
        print(p, [(i.filename, i.file_size, i.compress_type, i.header_offset) for i in z.infolist()])
PY
umount "$TMP/v"

echo "=== CHECK V08 FS STATS ==="
python3 -c '
import os, subprocess
for cmd in [["file", "'"$V08"'"], ["stat", "-c", "%s", "'"$V08"'"]]:
    print(subprocess.check_output(cmd, text=True).strip() if cmd[0]!="file" else "")
' 2>/dev/null || true
stat -c '%s %n' "$V08"

echo "=== ZIPALIGN + SIGN IN CHROOT ==="
cp "$P16/16-candidate-unsigned.apk" "$CHROOT/tmp/v09-unsigned.apk"
cp "$OUT/live.apk" "$CHROOT/tmp/v09-live.apk"
chroot "$CHROOT" /bin/bash -c '
set -euo pipefail
JDK=/work/prebuilts/jdk/jdk21/linux-x86
JAVA=$JDK/bin/java
ZIPALIGN=/work/out/host/linux-x86/bin/zipalign
AAPT2=/work/out/host/linux-x86/bin/aapt2
APKSIGNER=/work/prebuilts/sdk/tools/linux/lib/apksigner.jar
KEY=/work/build/make/target/product/security/testkey.pk8
CERT=/work/build/make/target/product/security/testkey.x509.pem

export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
"$ZIPALIGN" -f -p 4 /tmp/v09-unsigned.apk /tmp/v09-aligned.apk
"$ZIPALIGN" -c -v 4 /tmp/v09-aligned.apk
echo "--- LIVE RESOURCES ---"
"$AAPT2" dump resources /tmp/v09-live.apk > /tmp/res-live.txt
cat /tmp/res-live.txt
echo "--- LIVE BADGING ---"
"$AAPT2" dump badging /tmp/v09-live.apk | head -n 10

# Omit out/host/linux-x86/lib64 for apksigner.jar (avoid NativeCrypto conflict)
export LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli"
"$JAVA" -jar "$APKSIGNER" sign \
  --key "$KEY" --cert "$CERT" \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out /tmp/v09-signed.apk /tmp/v09-aligned.apk
"$JAVA" -jar "$APKSIGNER" verify --verbose --print-certs /tmp/v09-signed.apk
echo "--- SIGNED VS LIVE CERT ---"
"$JAVA" -jar "$APKSIGNER" verify --print-certs /tmp/v09-live.apk

export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
echo "--- SIGNED RESOURCES ---"
"$AAPT2" dump resources /tmp/v09-signed.apk > /tmp/res-new.txt
diff -u /tmp/res-live.txt /tmp/res-new.txt || true
echo "--- SIGNED BADGING ---"
"$AAPT2" dump badging /tmp/v09-signed.apk | head -n 10
echo "--- SIGNED XMLTREE ---"
"$AAPT2" dump xmltree /tmp/v09-signed.apk --file AndroidManifest.xml
'
cp "$CHROOT/tmp/v09-signed.apk" "$OUT/TB371FCFramework.apk"
rm -f "$CHROOT/tmp/v09-"* "$CHROOT/tmp/res-"*
sha256sum "$OUT/TB371FCFramework.apk" "$OUT/live.apk"
ls -la "$OUT/TB371FCFramework.apk"
