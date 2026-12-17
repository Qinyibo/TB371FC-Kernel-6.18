#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
B121=/var/tmp/tb371fc-los23-local-20261128/local-test-121-base
PACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH

echo "=== BUILD 3 MODULES ==="
make -C "$SRC" O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$(nproc)" \
    modules_prepare \
    drivers/mmc/host/sdhci-msm.ko \
    drivers/video/backlight/tb371fc-ktz8866.ko \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko

# Ensure Module.symvers / modpost CRC generation for these 3 modules:
for M in \
    drivers/mmc/host/sdhci-msm.ko \
    drivers/video/backlight/tb371fc-ktz8866.ko \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
    echo "Checking $OUT/$M:"
    ls -lh "$OUT/$M"
    modinfo "$OUT/$M" | grep -E "filename|vermagic|depends" || true
done

# Compare __platform_driver_register CRC in sdhci-msm.ko vs vmlinux.symvers
echo "=== CRC CHECK ==="
grep -E "__platform_driver_register\b" "$OUT/vmlinux.symvers" | head -n 3
llvm-nm -u "$OUT/drivers/mmc/host/sdhci-msm.ko" | grep "__platform_driver_register" || true
if command -v modprobe >/dev/null 2>&1; then
    modinfo "$OUT/drivers/mmc/host/sdhci-msm.ko" | head -n 10
fi

# Verify __crc presence via readelf or modprobe --dump-modversions
for M in \
    drivers/mmc/host/sdhci-msm.ko \
    drivers/video/backlight/tb371fc-ktz8866.ko \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
    echo "--- modversions $M ---"
    /sbin/modprobe --dump-modversions "$OUT/$M" 2>/dev/null | grep -E "__platform_driver_register|devm_gpiod_get_optional|module_layout" || true
done

echo "=== REPACK INITRAMFS ==="
rm -rf /tmp/ir121b
mkdir -p /tmp/ir121b
cd /tmp/ir121b
gzip -dc "$B121/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
cp -- "$OUT/drivers/mmc/host/sdhci-msm.ko" bin/sdhci-msm.ko
cp -- "$OUT/drivers/video/backlight/tb371fc-ktz8866.ko" bin/tb371fc-ktz8866.ko
cp -- "$OUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" bin/panel-novatek-nt36523.ko
find . -print0 | cpio --null -o -H newc --quiet | gzip -9 > "$B121/payload/initramfs.cpio.gz"
ls -lh "$B121/payload/initramfs.cpio.gz"
sha256sum bin/sdhci-msm.ko bin/tb371fc-ktz8866.ko bin/panel-novatek-nt36523.ko

echo "=== PACK TEST-121B ==="
bash "$PACK" 121b "$B121"
ls -lh /mnt/d/capture/test-121b-img/tb371fc-android16-firststage.img
sha256sum /mnt/d/capture/test-121b-img/tb371fc-android16-firststage.img
