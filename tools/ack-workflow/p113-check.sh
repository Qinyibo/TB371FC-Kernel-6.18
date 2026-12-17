#!/usr/bin/env bash
set -u
A=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== drmm_kfree available? ==="
grep -rn 'void drmm_kfree' "$A/include/drm/drm_managed.h" "$A/drivers/gpu/drm/drm_managed.c" 2>/dev/null | head -4
echo
echo "=== dpu_hw_ctl_init allocation ==="
sed -n '/^struct dpu_hw_ctl \*dpu_hw_ctl_init/,/^}/p' "$A/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_ctl.c" | head -18
echo
echo "=== dpu_hw_intf_init allocation ==="
sed -n '/^struct dpu_hw_intf \*dpu_hw_intf_init/,/^}/p' "$A/drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c" | head -16
echo
echo "=== what dpu_rm does with those objects (free path) ==="
grep -n 'drmm_kfree\|kfree(hw)\|kfree(' "$A/drivers/gpu/drm/msm/disp/dpu1/dpu_rm.c" | head -8
