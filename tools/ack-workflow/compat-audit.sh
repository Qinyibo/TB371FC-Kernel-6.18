#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== our tree: lenovo,tb371fc-dsi-phy-7nm mapping ==="
grep -rn -A2 'lenovo,tb371fc-dsi-phy-7nm' "$OUR/drivers/gpu/drm/msm/dsi/phy/" | head -20
echo
echo "=== our tree vs ACK: dsi_phy.c diff ==="
diff -u "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c" "$OUR/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c" | head -40
echo
echo "=== other board-specific compatibles in our DTB under mdss ==="
DTB=/var/tmp/verify-090/rd/payload/board.dtb
for n in dsi@ae94000/panel@0 dsi@ae96000/panel@0 display-controller@ae01000; do
  printf '%-34s %s\n' "$n" "$(fdtget -t s "$DTB" /soc@0/display-subsystem@ae00000/$n compatible 2>/dev/null || echo '-')"
done
echo
echo "=== ACK panel driver: does it know our panel compatible? ==="
grep -rn 'tb371fc\|nt36532' "$ACK/drivers/gpu/drm/panel/" 2>/dev/null | head -10 || echo "(no match in ACK panel dir)"
echo
echo "=== our tree panel driver match ==="
grep -rn 'tb371fc' "$OUR/drivers/gpu/drm/panel/" 2>/dev/null | head -10
