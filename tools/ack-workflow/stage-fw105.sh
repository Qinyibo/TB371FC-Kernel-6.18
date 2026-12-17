#!/usr/bin/env bash
set -eu
FW=/var/tmp/verify-094/inner/lib/firmware
DST=/mnt/d/capture/fw105
rm -rf "$DST"
mkdir -p "$DST/qcom/sm8250/lenovo/tb371fc"
cp "$FW/qcom/a650_sqe.fw" "$FW/qcom/a650_gmu.bin" "$DST/qcom/"
cp "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.mdt" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b00" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b01" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b02" \
   "$DST/qcom/sm8250/lenovo/tb371fc/"
echo "=== staged ==="
find "$DST" -type f -printf '%P  %s bytes\n' | sort
echo
find "$DST" -type f -exec sha256sum {} \; | sort
