#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
B121=/var/tmp/tb371fc-los23-local-20261128/local-test-121b
B123=/var/tmp/tb371fc-los23-local-20261128/local-test-123-base
PACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH

echo "=== BUILD panel-novatek-nt36523.ko ONLY ==="
make -C "$SRC" O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$(nproc)" \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko

MOD="$OUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko"
ls -lh "$MOD"
modinfo "$MOD" | grep -E "filename|vermagic|depends" || true

echo "=== CRC CHECK (vmlinux.symvers vs modprobe) ==="
grep -E "\bmodule_layout\b" "$OUT/vmlinux.symvers" | head -n 5
/sbin/modprobe --dump-modversions "$MOD" 2>/dev/null | grep -E "module_layout" || true

echo "=== CLONE B121 -> B123 & REPACK INITRAMFS ==="
rm -rf "$B123"
cp -a "$B121" "$B123"

rm -rf /tmp/ir121_chk /tmp/ir123
mkdir -p /tmp/ir121_chk /tmp/ir123
(cd /tmp/ir121_chk && gzip -dc "$B121/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames bin/panel-novatek-nt36523.ko)
OLD_SHA=$(sha256sum /tmp/ir121_chk/bin/panel-novatek-nt36523.ko | awk '{print $1}')

cd /tmp/ir123
gzip -dc "$B123/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
cp -- "$MOD" bin/panel-novatek-nt36523.ko
NEW_SHA=$(sha256sum bin/panel-novatek-nt36523.ko | awk '{print $1}')
echo "panel-novatek-nt36523.ko B121=$OLD_SHA"
echo "panel-novatek-nt36523.ko B123=$NEW_SHA"
[ "$OLD_SHA" != "$NEW_SHA" ] || { echo "ERROR: ko sha unchanged"; exit 1; }

find . -print0 | cpio --null -o -H newc --quiet | gzip -9 > "$B123/payload/initramfs.cpio.gz"
ls -lh "$B123/payload/initramfs.cpio.gz"

echo "=== VERIFY UNCHANGED IMAGE & CMDLINE ==="
IMG_SHA=$(sha256sum "$B123/payload/Image" | awk '{print $1}')
echo "Image sha256=$IMG_SHA"
[ "$IMG_SHA" = "4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211" ] || { echo "ERROR: Image changed"; exit 1; }
cat "$B123/payload/cmdline"
grep -q "irqchip.gicv3_pseudo_nmi=1" "$B123/payload/cmdline"
grep -q "nmi_watchdog=1" "$B123/payload/cmdline"

echo "=== PACK TEST-123-60HZ ==="
bash "$PACK" 123-60hz "$B123"
OUT_IMG=/mnt/d/capture/test-123-60hz-img/tb371fc-android16-firststage.img
ls -lh "$OUT_IMG"
STAT_SZ=$(stat -c %s "$OUT_IMG")
echo "Image bytes=$STAT_SZ (limit 104857600)"
[ "$STAT_SZ" -lt 104857600 ] || { echo "ERROR: image >= 0x6400000"; exit 1; }
sha256sum "$OUT_IMG"
