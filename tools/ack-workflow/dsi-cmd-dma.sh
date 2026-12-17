#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
D=$ACK/drivers/gpu/drm/msm/dsi

echo "=== dsi_ctrl: cmd dma buffer allocation and address programming ==="
grep -n 'cmd_buf\|CMD_DMA\|dma_addr\|dma_map\|iova\|virt_to_phys\|dma_alloc' "$D/dsi_ctrl.c" | head -40

echo
echo "=== dsi_ctrl: kickoff / cmd_tx ==="
grep -n 'dsi_ctrl_cmd_tx\|dsi_ctrl_kickoff\|DSI_CMD_DMA_CTRL\|dsi_ ctrl.*dma' "$D/dsi_ctrl.c" | head -20

echo
echo "=== dsi_host: cmd buffer path ==="
grep -n 'cmd_buf\|dsi_cmd_tx\|dma_addr\|msm_gem' "$D/dsi_host.c" | head -30

echo
echo "=== dsi.xml / hw dma base setup ==="
grep -rn 'CMD_DMA_BASE\|dma_base\|src0\|DSI_CMD_DMA' "$D"/dsi_ctrl.c | head -20
