#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== files differing under drivers/mmc (recursive) ==="
diff -rq "$ACK/drivers/mmc" "$OUR/drivers/mmc" 2>/dev/null | sed 's#/var/tmp/ack-61865-build/src/kernel_common-[0-9a-f]*#ACK#; s#/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source#OURS#' || true
echo
echo "=== any sdhci / regulator / power-domain diffs elsewhere? ==="
for sub in drivers/mmc/core drivers/mmc/host drivers/regulator drivers/interconnect drivers/clk/qcom; do
  d=$(diff -rq "$ACK/$sub" "$OUR/$sub" 2>/dev/null | wc -l)
  printf '%-26s differing entries: %s\n' "$sub" "$d"
done
echo
echo "=== our tree: does it contain the redriver patch (0005) applied? ==="
grep -c 'redriver_power_gpio' "$OUR/drivers/mmc/host/sdhci-msm.c"
echo "=== ACK tree: ==="
grep -c 'redriver_power_gpio' "$ACK/drivers/mmc/host/sdhci-msm.c" || true
