#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
for f in drivers/gpu/drm/msm/adreno/a6xx_catalog.c drivers/gpu/drm/msm/adreno/adreno_gpu.h; do
    echo "######## $f ########"
    diff -u "$ACK/$f" "$OUR/$f" | sed -n '3,120p'
    echo
done
echo "######## a6xx_gpu.c (first 130 lines of diff) ########"
diff -u "$ACK/drivers/gpu/drm/msm/adreno/a6xx_gpu.c" "$OUR/drivers/gpu/drm/msm/adreno/a6xx_gpu.c" | sed -n '3,140p'
