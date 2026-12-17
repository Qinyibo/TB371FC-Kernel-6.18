#!/usr/bin/env bash
set -euo pipefail

B123=/var/tmp/tb371fc-los23-local-20261128/local-test-123-60hz
B129=/var/tmp/tb371fc-los23-local-20261128/local-test-129-base
PACK=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh

rm -rf "$B129"
cp -a "$B123" "$B129"

OLD_LINE=$(tr -d '\r\n' < "$B123/payload/cmdline")
printf '%s maxcpus=1\n' "$OLD_LINE" > "$B129/payload/cmdline"

echo "=== VERIFY UNCHANGED IMAGE & INITRAMFS ==="
IMG_SHA=$(sha256sum "$B129/payload/Image" | awk '{print $1}')
echo "Image sha256=$IMG_SHA"
[ "$IMG_SHA" = "4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211" ] || { echo "ERROR: Image mismatch"; exit 1; }

IR123=$(sha256sum "$B123/payload/initramfs.cpio.gz" | awk '{print $1}')
IR129=$(sha256sum "$B129/payload/initramfs.cpio.gz" | awk '{print $1}')
echo "initramfs B123=$IR123"
echo "initramfs B129=$IR129"
[ "$IR123" = "$IR129" ] || { echo "ERROR: initramfs mismatch"; exit 1; }

echo "=== CMDLINE DIFF ==="
diff -u "$B123/payload/cmdline" "$B129/payload/cmdline" || true

echo "=== PACK TEST-129-MAXCPUS1 ==="
bash "$PACK" 129-maxcpus1 "$B129"
OUT_IMG=/mnt/d/capture/test-129-maxcpus1-img/tb371fc-android16-firststage.img
ls -lh "$OUT_IMG"
STAT_SZ=$(stat -c %s "$OUT_IMG")
echo "Image bytes=$STAT_SZ (limit 104857600)"
[ "$STAT_SZ" -lt 104857600 ] || { echo "ERROR: image >= 0x6400000"; exit 1; }
sha256sum "$OUT_IMG"
