#!/bin/bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
echo "=== ACK dsi_drv of_match ==="
grep -n -A30 'static const struct of_device_id dt_match' "$ACK/drivers/gpu/drm/msm/dsi/dsi_drv.c" | head -40
echo
echo "=== ACK: mdss-dsi-ctrl anywhere? ==="
grep -rn 'mdss-dsi-ctrl' "$ACK/drivers/gpu/drm/msm/" | head -5
echo
echo "=== our dsi_drv diff vs ACK ==="
diff -u "$ACK/drivers/gpu/drm/msm/dsi/dsi_drv.c" "$OUR/drivers/gpu/drm/msm/dsi/dsi_drv.c" | head -30
