#!/bin/bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
echo "=== ACK: quirk defines (lines 40-62) ==="
sed -n '40,62p' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c"
echo
echo "=== OUR: quirk defines (lines 40-64) ==="
sed -n '40,64p' "$OUR/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c"
echo
echo "=== PRE_V4_1 mentions in ACK (after copy = OUR file) ==="
grep -n 'PRE_V4_1' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head
echo
echo "=== build log tail ==="
tail -6 /var/tmp/ack-61865-build/logs/display-port-097.log
echo
echo "=== any compile error so far? ==="
grep -iE 'error:|Error [0-9]' /var/tmp/ack-61865-build/logs/display-port-097.log | head -5 || echo "(none yet)"
