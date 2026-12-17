#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
G=$ACK/drivers/gpu/drm/msm

echo "######## msm_fb.c: msm_framebuffer_prepare ########"
sed -n '/^int msm_framebuffer_prepare/,/^}/p' "$G/msm_fb.c"

echo
echo "######## msm_drv.c: msm_context_vm / context list ########"
grep -n 'msm_context_vm\|static const struct msm_context\|MSM_CONTEXT' "$G/msm_drv.c" | head -20
sed -n '/static const struct msm_context msm_contexts/,/};/p' "$G/msm_drv.c" | head -30

echo
echo "######## how a msm_context ties to an iommu domain ########"
grep -rn 'iommu\|domain' "$G/msm_drv.c" | head -25

echo
echo "######## msm_gem.c: msm_gem_get_iova ########"
sed -n '/^int msm_gem_get_iova/,/^}/p' "$G/msm_gem.c"

echo
echo "######## msm_gem_vma.c: map path (iommu_map_sgtable?) ########"
grep -n 'iommu_map\|map_sgtable\|msm_iommu\|vm->domain' "$G/msm_gem_vma.c" | head -15
