#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== our tree: dsi_phy_7nm_tb371fc_cfgs definition ==="
grep -rn -A22 'dsi_phy_7nm_tb371fc_cfgs\s*=' "$OUR/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head -30
echo
echo "=== ACK: dsi_phy_7nm_cfgs definition ==="
grep -rn -A22 'dsi_phy_7nm_cfgs\s*=' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head -30
echo
echo "=== our tree: whole dsi_phy_7nm.c diff vs ACK ==="
diff -u "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" "$OUR/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head -60
echo
echo "=== our tree: dsi_phy.h diff ==="
diff -u "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy.h" "$OUR/drivers/gpu/drm/msm/dsi/phy/dsi_phy.h" | head -30
