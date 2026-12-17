#!/usr/bin/env bash
set -u
G=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/disp/dpu1
echo "=== mmu init call sites ==="
grep -n '_dpu_kms_mmu_init' "$G/dpu_kms.c"
echo
echo "=== context around the call inside dpu_kms_hw_init ==="
n=$(awk '/^static int dpu_kms_hw_init\(struct msm_kms \*kms\)$/{print NR}' "$G/dpu_kms.c" | tail -1)
echo "hw_init starts at line $n"
awk -v s="$n" 'NR>=s-2 && NR<=s+120 {print NR": "$0}' "$G/dpu_kms.c"
echo
echo "=== hw init helpers ==="
grep -rn 'struct dpu_hw_intf \*dpu_hw_intf_init\|struct dpu_hw_ctl \*dpu_hw_ctl_init' "$G"/*.c "$G"/*.h | head
