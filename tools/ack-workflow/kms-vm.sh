#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
G=$ACK/drivers/gpu/drm/msm

echo "=== kms->vm creation ==="
grep -rn 'kms->vm\s*=\|->vm = ' "$G" | head -10
echo
echo "=== dpu_kms vm / gpuvm ops ==="
grep -rn 'vm\|gpuvm' "$G/disp/dpu1/dpu_kms.c" | grep -i 'vm' | head -15
echo
echo "=== msm_gpuvm ops (who does the actual iommu mapping) ==="
grep -rn 'struct drm_gpuvm_ops\|\.map_=' "$G/msm_gem_vma.c" | head -10
sed -n '/static const struct drm_gpuvm_ops vm_ops/,/};/p' "$G/msm_gem_vma.c"
echo
echo "=== iommu attach / domain in msm_drv probe ==="
sed -n '/iommu's*which can map/,+12p' "$G/msm_drv.c" 2>/dev/null | head -30
grep -n 'iommu' "$G/msm_drv.c" | head -20
echo
echo "=== MSM_GPU_VM / KMS VM type definitions ==="
grep -rn 'MSM_VM_\|enum msm_vm_type\|kms->vm' "$G/msm_drv.h" "$G/msm_kms.h" 2>/dev/null | head -15
