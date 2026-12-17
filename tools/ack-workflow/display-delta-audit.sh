#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== clk/qcom differences ==="
diff -rq "$ACK/drivers/clk/qcom" "$OUR/drivers/clk/qcom" 2>/dev/null | sed 's#.*/##' | head -30
echo
echo "=== interconnect differences ==="
diff -rq "$ACK/drivers/interconnect" "$OUR/drivers/interconnect" 2>/dev/null | sed 's#.*/##' | head -20
echo
echo "=== regulator differences ==="
diff -rq "$ACK/drivers/regulator" "$OUR/drivers/regulator" 2>/dev/null | sed 's#.*/##' | head -20
echo
echo "=== display/GPU related files differing anywhere ==="
for d in drivers/gpu/drm/msm drivers/gpu/drm/panel drivers/iommu drivers/phy drivers/soc/qcom; do
  echo "--- $d ---"
  diff -rq "$ACK/$d" "$OUR/$d" 2>/dev/null | sed "s#$ACK/##; s#$OUR/##" | head -20
done
