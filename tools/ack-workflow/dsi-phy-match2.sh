#!/bin/bash
set -u
DTB=/var/tmp/verify-090/rd/payload/board.dtb
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
M=/soc@0/display-subsystem@ae00000
echo "=== correct node paths ==="
for n in dsi@ae94000 phy@ae94400 dsi@ae96000 phy@ae96400 display-controller@ae01000; do
  printf '%-28s status=%-9s compatible=%s\n' "$n" \
    "$(fdtget -t s "$DTB" "$M/$n" status 2>/dev/null || echo '?')" \
    "$(fdtget -t s "$DTB" "$M/$n" compatible 2>/dev/null || echo 'MISSING')"
done
echo
echo "=== ACK dsi-phy of_match table (full) ==="
sed -n '505,570p' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c"
echo
echo "=== does ACK support sm8250 (7nm) dsi phy? ==="
grep -rn 'sm8250\|7nm' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c" | head -20
