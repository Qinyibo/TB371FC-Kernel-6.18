#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== full diff of sdhci-msm.c (ACK -> ours) ==="
diff -u "$ACK/drivers/mmc/host/sdhci-msm.c" "$OUR/drivers/mmc/host/sdhci-msm.c"
