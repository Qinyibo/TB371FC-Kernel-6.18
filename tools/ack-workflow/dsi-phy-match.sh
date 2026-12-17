#!/bin/bash
set -u
DTB=/var/tmp/verify-090/rd/payload/board.dtb
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== our DTB: mdss children ==="
fdtget -l "$DTB" /soc@0/display-subsystem@ae00000 2>/dev/null
echo
echo "=== phy compatibles in our DTB ==="
for n in ae94400.phy ae96400.phy; do
  printf '%-12s status=%s compatible=%s\n' "$n" \
    "$(fdtget -t s "$DTB" /soc@0/$n status 2>/dev/null || echo '?')" \
    "$(fdtget -t s "$DTB" /soc@0/$n compatible 2>/dev/null || echo 'MISSING')"
done
echo
echo "=== ACK dsi phy driver of_match ==="
sed -n '1,40p' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | grep -n 'compatible' || true
grep -rn 'compatible' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head
echo
echo "=== ACK: platform_driver names for dsi phy ==="
grep -n 'platform_driver\|\.name\s*=' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" | head
echo
echo "=== ACK: msm_dsi_phy of_match table (dsi_phy.c) ==="
grep -rn 'qcom,dsi-phy' "$ACK/drivers/gpu/drm/msm/dsi/" | head -10
