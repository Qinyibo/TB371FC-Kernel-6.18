#!/bin/bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
echo "=== ACK: dsi ctrl of_match (sm8250?) ==="
grep -rn 'sm8250-dsi-ctrl' "$ACK/drivers/gpu/drm/msm/dsi/" | head -5
echo
echo "=== ACK: panel-novatek-nt36523 of_match ==="
grep -n -A20 'of_device_id.*nt36523\|static const struct of_device_id' "$ACK/drivers/gpu/drm/panel/panel-novatek-nt36523.c" | head -30
echo
echo "=== our tree: same table ==="
grep -n -A20 'static const struct of_device_id' "$OUR/drivers/gpu/drm/panel/panel-novatek-nt36523.c" | head -30
echo
echo "=== panel driver size diff ==="
wc -l "$ACK/drivers/gpu/drm/panel/panel-novatek-nt36523.c" "$OUR/drivers/gpu/drm/panel/panel-novatek-nt36523.c"
