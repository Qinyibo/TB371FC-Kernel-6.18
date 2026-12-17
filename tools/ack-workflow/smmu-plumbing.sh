#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
G=$ACK/drivers/gpu/drm/msm

echo "=== aspace / domain plumbing ==="
grep -rn 'aspace' "$G/msm_kms.h" "$G/msm_drv.c" "$G/msm_gem.h" 2>/dev/null | head -20
echo
echo "=== who creates the display iommu domain ==="
grep -rn 'iommu_domain_alloc\|msm_iommu_get_ctx\|MSM_IOMMU_DOMAIN_' "$G" | head -20
echo
echo "=== framebuffer -> iova mapping ==="
grep -rn 'msm_framebuffer_prepare\|msm_gem_kms_map\|dma_buf_map_attachment\|msm_gem_get_iova' "$G" | head -20
echo
echo "=== DPU plane iova usage ==="
grep -rn 'iova\|MSM_FORMAT' "$G/disp/dpu1/dpu_plane.c" | grep -i 'iova' | head -15
echo
echo "=== SSDG / SSPP start sequence (bootloader takeover) ==="
grep -rn 'dpu_hw_sspp_setup_sourceaddress\|SSPP_SRC0_ADDR\|dpu_hw_ctl_clear_all_blendstages\|dpu_hw_ctl_reset_intf_cfg' "$G/disp/dpu1/" | head -15
