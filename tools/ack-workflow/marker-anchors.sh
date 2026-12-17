#!/bin/bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
show() { echo "--- $1 ---"; grep -n "$2" "$ACK/$1" | head -6; }
show drivers/gpu/drm/msm/msm_drv.c 'msm_pdev_probe\|msm_drm_init(struct\|component_master_add'
show drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c 'dpu_kms_hw_init\|dpu_kms_init('
show drivers/gpu/drm/msm/dsi/phy/dsi_phy.c 'dsi_phy_driver_probe\|msm_dsi_phy_enable\|msm_dsi_phy_init'
show drivers/gpu/drm/msm/dsi/dsi.c 'msm_dsi_dev_probe\|dsi_host_init'
show drivers/gpu/drm/msm/dsi/dsi_host.c 'int dsi_host_init\|msm_dsi_host_register\|dsi_display_bind'
show drivers/gpu/drm/msm/adreno/a6xx_gpu.c 'a6xx_gpu_init\|adreno_gpu_init'
show drivers/gpu/drm/msm/adreno/a6xx_gmu.c 'int a6xx_gmu_init\|a6xx_gmu_resume'
