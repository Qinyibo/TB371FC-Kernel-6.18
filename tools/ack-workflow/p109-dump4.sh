#!/usr/bin/env bash
set -u
G=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/disp/dpu1
echo "=== hw_intf / hw_ctl constructors ==="
grep -rn 'dpu_hw_intf_init\|dpu_hw_ctl_init' "$G"/*.c "$G"/*.h | head -8
echo
echo "=== INTF timing enable register + helper ==="
grep -n 'INTF_TIMING_ENGINE_EN\|dpu_hw_intf_enable_timing' "$G/dpu_hw_intf.c" "$G/dpu_hw_intf.h" | head -8
echo
echo "=== catalog intf/ctl entry types ==="
grep -n -A8 'struct dpu_hw_intf_cfg {' "$G/dpu_hw_catalog.h" | head -14
grep -n -A6 'struct dpu_hw_ctl_cfg {' "$G/dpu_hw_catalog.h" | head -12
echo
echo "=== err label in hw_init ==="
awk 'NR>=1180 && NR<=1200 {print NR": "$0}' "$G/dpu_kms.c"
