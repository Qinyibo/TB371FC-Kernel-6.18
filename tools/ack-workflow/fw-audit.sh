#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== a650 catalog entries (firmware names) ==="
grep -n -B4 -A18 'ADRENO_CHIP_IDS(0x06030001)\|a650' "$ACK/drivers/gpu/drm/msm/adreno/a6xx_catalog.c" | head -60
echo
echo "=== any other 650 firmware refs ==="
grep -rn 'a650\|a660' "$ACK/drivers/gpu/drm/msm/adreno/" | head -15
echo
echo "=== verified firmware files in the 094 initramfs extraction ==="
FW=/var/tmp/verify-094/inner/lib/firmware
ls -l "$FW/qcom/a650_sqe.fw" 2>/dev/null
ls -l "$FW/qcom/sm8250/lenovo/tb371fc/" 2>/dev/null
echo
echo "=== sha256 of all a650* files we have ==="
find "$FW" -name 'a650*' -type f -exec sha256sum {} \; 2>/dev/null
echo
echo "=== also the graphics-vendor copy ==="
find /var/tmp/tb371fc-graphics-vendor-v2r2/v2/tree/firmware -name 'a650*' -type f -exec sha256sum {} \; 2>/dev/null
