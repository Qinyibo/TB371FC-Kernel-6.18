#!/usr/bin/env bash
set -u
F=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/dsi/dsi_host.c
echo "=== msm_dsi_host_xfer_prepare ==="
awk '/static int msm_dsi_host_xfer_prepare\(/{f=1} f{print NR": "$0} f && /^}/{exit}' "$F"
echo
echo "=== xfer_commit / xfer_unprepare ==="
awk '/static void msm_dsi_host_xfer_commit\(/{f=1} f{print NR": "$0} f && /^}/{exit}' "$F"
echo
echo "=== dsi_clk_ctrl variants ==="
grep -n 'dsi_clk_ctrl\|DSI_CLK_CTRL' "$F" | head -12
echo
echo "=== CTRL/STATUS0/INTR/DMA register defs ==="
grep -n '#define DSI_CTRL\|#define DSI_STATUS\|#define DSI_INTR_CTRL\|#define DSI_CMD_DMA_CTRL\|#define DSI_DMA_LEN\|#define DSI_CMD_DMA_BASE\|CMD_DMA_DONE' "$F" | head -20
