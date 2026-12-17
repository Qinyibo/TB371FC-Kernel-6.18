#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
G=$ACK/drivers/gpu/drm/msm

echo "######## 1. dpu_hw_sspp_setup_sourceaddress ########"
sed -n '/^static void dpu_hw_sspp_setup_sourceaddress/,/^}/p' "$G/disp/dpu1/dpu_hw_sspp.c"

echo
echo "######## 2. dpu_plane: call site + layout fields ########"
sed -n '1350,1395p' "$G/disp/dpu1/dpu_plane.c"

echo
echo "######## 3. dsi_host: tx iova helper ########"
sed -n '1425,1450p' "$G/dsi/dsi_host.c"

echo
echo "######## 4. arm-smmu: unhandled context fault print ########"
grep -n 'Unhandled context fault\|arm_smmu_context_fault' "$ACK/drivers/iommu/arm/arm-smmu/arm-smmu.c" | head
sed -n '/static irqreturn_t arm_smmu_context_fault/,/^}/p' "$ACK/drivers/iommu/arm/arm-smmu/arm-smmu.c" | head -60

echo
echo "######## 5. msm_kms_init_vm (domain setup point) ########"
grep -rn 'msm_kms_init_vm' "$G" | head -5
sed -n '/struct drm_gpuvm \*msm_kms_init_vm/,/^}/p' "$G/msm_kms.c" 2>/dev/null | head -40
