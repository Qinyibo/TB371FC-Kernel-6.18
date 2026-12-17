#!/bin/bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
echo "=== 1. quirk bit usage in ACK dsi_phy_7nm.c ==="
grep -n 'DSI_PHY_7NM_QUIRK_V[0-9_]*\s*BIT' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c"
echo "-- BIT(6) used anywhere in that file before our patch? --"
grep -n 'BIT(6)' "$ACK/drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c" || echo "(now only our TB371FC one)"
echo
echo "=== 2. CONFIG_DRM_MSM_DSI_7NM_PHY ==="
grep -n 'CONFIG_DRM_MSM_DSI_7NM_PHY' "$OUT/.config"
echo
echo "=== 3. patch 0007 present in ACK? ==="
grep -n -B3 -A3 'drm_dsc_get_bpp_int(dsc)' "$ACK/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c"
