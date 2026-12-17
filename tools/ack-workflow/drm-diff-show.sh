#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
for f in drivers/gpu/drm/msm/msm_io_utils.c \
         drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c \
         drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c \
         drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c \
         drivers/gpu/drm/msm/adreno/a6xx_gmu.c; do
    echo "######## $f ########"
    diff -u "$ACK/$f" "$OUR/$f" | sed -n '3,200p'
    echo
done
