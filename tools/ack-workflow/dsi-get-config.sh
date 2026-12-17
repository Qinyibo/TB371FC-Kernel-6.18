#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
H=$ACK/drivers/gpu/drm/msm/dsi/dsi_host.c
echo "=== dsi_get_config ==="
grep -n 'dsi_get_config' "$H"
echo
echo "--- body ---"
awk '/^int dsi_get_config|dsi_get_config\(struct msm_dsi \*dsi\)/,/^}/' "$H" | head -60
echo
echo "=== runtime pm calls in dsi_host.c ==="
grep -n 'pm_runtime_' "$H" | head -30
echo
echo "=== clk_ctrl / enable paths ==="
grep -n 'dsi_clk_ctrl\|dsi_link_clk\|clk_prepare_enable\|regulator_enable' "$H" | head -25
