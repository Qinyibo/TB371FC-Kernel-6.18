#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== our tree: commits touching sdhci-msm ==="
git -C "$OUR" log --oneline -- drivers/mmc/host/sdhci-msm.c 2>/dev/null | head -12
echo
echo "=== our tree: commits touching mmc core ==="
git -C "$OUR" log --oneline -- drivers/mmc/core drivers/mmc/host 2>/dev/null | head -20
echo
echo "=== file sizes ==="
wc -l "$OUR/drivers/mmc/host/sdhci-msm.c" "$ACK/drivers/mmc/host/sdhci-msm.c"
echo
echo "=== diff stat ==="
diff -u "$ACK/drivers/mmc/host/sdhci-msm.c" "$OUR/drivers/mmc/host/sdhci-msm.c" | diffstat 2>/dev/null || \
  diff -u "$ACK/drivers/mmc/host/sdhci-msm.c" "$OUR/drivers/mmc/host/sdhci-msm.c" | grep -c '^[+-]'
echo
echo "=== quirk keywords in our version ==="
grep -nE 'pwr_gpio|det_gpio|BHT|bht|driver_strength|DS=|tb371fc|lenovo' "$OUR/drivers/mmc/host/sdhci-msm.c" | head -40
