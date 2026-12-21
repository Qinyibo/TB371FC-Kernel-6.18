#!/bin/sh
set -eu
ROOT=/mnt/e/TB371FC-Repair-1219
P16=$ROOT/live-1221-fc-r5/perf
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay

mkdir -p "$OUT"
echo "=== 1. FIND APKSIGNER.JAR & SIGNAPK.JAR ==="
find "$W/prebuilts" "$W/out/host" "$W/out/soong/.intermediates/tools/apksig" -name 'apksigner.jar' -o -name 'signapk.jar' 2>/dev/null | head -n 20 || true
echo "=== 2. FIND LIBHWUI IN NINJA & INTERMEDIATES ==="
find "$W/out/soong/.intermediates/frameworks/base/libs/hwui" -maxdepth 3 2>/dev/null | head -n 20 || true
grep -m 6 'libhwui\.so:' "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | cut -c1-180 || true
echo "=== 3. FIND RRO TARGETS & V08 OVERLAY ==="
ls -la "$W/device/lenovo/tb371fc/rro/TB371FCFramework/res/values/" 2>&1 || true
echo "=== 4. CHECK V08 DIR & PACK TOOLS ==="
command -v mkfs.erofs fsck.erofs dump.erofs 2>&1 || true
chroot "$CHROOT" /bin/bash -c 'which mkfs.erofs fsck.erofs dump.erofs python3 openssl 2>&1 || true'
ls -la "$ROOT/live-1221-fc-r5/shade47/" 2>&1 | head -n 10 || true
echo "=== 5. CHECK V06/V08 PACK SCRIPTS IN SCRATCH ==="
ls -la <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/*.sh | tail -n 25
