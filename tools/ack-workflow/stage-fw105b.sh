#!/usr/bin/env bash
# Stage the firmware exactly as the kernel will ask for it:
#   a650_sqe.fw / a650_gmu.bin            -> <dir>/a650_sqe.fw
#   zap shader (per DT firmware-name)     -> <dir>/qcom/sm8250/lenovo/tb371fc/a650_zap.*
set -eu
FW=/var/tmp/verify-094/inner/lib/firmware
DST=/mnt/d/capture/fw105b
rm -rf "$DST"
mkdir -p "$DST/qcom/sm8250/lenovo/tb371fc"
cp "$FW/qcom/a650_sqe.fw" "$FW/qcom/a650_gmu.bin" "$DST/"
cp "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.mdt" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b00" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b01" \
   "$FW/qcom/sm8250/lenovo/tb371fc/a650_zap.b02" \
   "$DST/qcom/sm8250/lenovo/tb371fc/"
echo "=== layout ==="
find "$DST" -type f -printf '%P  %s\n' | sort
