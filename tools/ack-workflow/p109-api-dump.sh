#!/usr/bin/env bash
set -u
G=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/disp/dpu1

echo "######## dpu_hw_intf ops ########"
sed -n '/struct dpu_hw_intf_ops {/,/};/p' "$G/dpu_hw_intf.h"

echo
echo "######## dpu_hw_ctl ops (subset) ########"
sed -n '/struct dpu_hw_ctl_ops {/,/};/p' "$G/dpu_hw_ctl.h" | grep -n 'void\|int\|u32' | head -40

echo
echo "######## existing CTL reset helper ########"
grep -n 'reset_intf_cfg\|dpu_hw_ctl_reset\|ctl_reset' "$G"/dpu_hw_ctl.c "$G"/dpu_hw_ctl.h | head -10

echo
echo "######## catalog fields: intf / ctl / sspp ########"
grep -n 'intf_count\|ctl_count\|sspp_count\|struct dpu_hw_intf_cfg \*intf\|struct dpu_hw_ctl \*ctl' "$G/dpu_hw_catalog.h" | head -12

echo
echo "######## dpu_kms struct: hw_intf / hw_ctl arrays ########"
grep -n 'hw_intf\|hw_ctl\|hw_sspp\|catalog' "$G/dpu_kms.h" | head -15

echo
echo "######## dpu_kms_hw_init: catalog + mmu_init order ########"
grep -n 'catalog\|_dpu_kms_mmu_init\|pm_runtime_resume' "$G/dpu_kms.c" | sed -n '1,40p'
