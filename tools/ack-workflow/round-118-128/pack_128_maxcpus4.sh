#!/usr/bin/env bash
set -euo pipefail

B123=/var/tmp/tb371fc-los23-local-20261128/local-test-123-60hz
B128=/var/tmp/tb371fc-los23-local-20261128/local-test-128-base
PACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh

rm -rf "$B128"
cp -a "$B123" "$B128"

OLD_LINE=$(tr -d '\r\n' < "$B123/payload/cmdline")
printf '%s maxcpus=4\n' "$OLD_LINE" > "$B128/payload/cmdline"

echo "=== VERIFY UNCHANGED IMAGE & INITRAMFS ==="
IMG_SHA=$(sha256sum "$B128/payload/Image" | awk '{print $1}')
echo "Image sha256=$IMG_SHA"
[ "$IMG_SHA" = "4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211" ] || { echo "ERROR: Image mismatch"; exit 1; }

IR123=$(sha256sum "$B123/payload/initramfs.cpio.gz" | awk '{print $1}')
IR128=$(sha256sum "$B128/payload/initramfs.cpio.gz" | awk '{print $1}')
echo "initramfs B123=$IR123"
echo "initramfs B128=$IR128"
[ "$IR123" = "$IR128" ] || { echo "ERROR: initramfs mismatch"; exit 1; }

echo "=== CMDLINE DIFF ==="
diff -u "$B123/payload/cmdline" "$B128/payload/cmdline" || true

echo "=== PACK TEST-128-MAXCPUS4 ==="
bash "$PACK" 128-maxcpus4 "$B128"
OUT_IMG=/mnt/d/capture/test-128-maxcpus4-img/tb371fc-android16-firststage.img
ls -lh "$OUT_IMG"
STAT_SZ=$(stat -c %s "$OUT_IMG")
echo "Image bytes=$STAT_SZ (limit 104857600)"
[ "$STAT_SZ" -lt 104857600 ] || { echo "ERROR: image >= 0x6400000"; exit 1; }
sha256sum "$OUT_IMG"
