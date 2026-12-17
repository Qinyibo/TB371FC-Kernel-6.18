#!/usr/bin/env bash
set -u
G=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/disp/dpu1
echo "######## dpu_kms.h struct fields ########"
sed -n '/^struct dpu_kms {/,/^};/p' "$G/dpu_kms.h"
echo
echo "######## dpu_kms_hw_init: from catalog to mmu init ########"
awk '/static int dpu_kms_hw_init\(struct msm_kms \*kms\)/{f=1} f{print NR": "$0} f && /_dpu_kms_mmu_init|dpu_kms_mmu_init/{c++} f && c && /^}/{exit}' "$G/dpu_kms.c" | sed -n '1,80p'
echo
echo "######## mmu init function ########"
grep -n '_dpu_kms_mmu_init\|dpu_kms_mmu_init' "$G/dpu_kms.c"
