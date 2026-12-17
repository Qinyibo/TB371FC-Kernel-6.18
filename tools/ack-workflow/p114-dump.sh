#!/usr/bin/env bash
set -u
A=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
F=$A/drivers/gpu/drm/msm/dsi/dsi_host.c
echo "=== TRIG_CTRL / BLOCK_DMA_WITHIN_FRAME usage ==="
grep -n 'TRIG_CTRL\|BLOCK_DMA_WITHIN_FRAME\|TRIGGER_SW' "$F" | head -20
echo
echo "=== dsi_cmd_dma_tx body ==="
sed -n '/static int dsi_cmd_dma_tx(/,/^}/p' "$F"
echo
echo "=== dsi_cmd_dma_add tail (dma base/len writes) ==="
grep -n 'REG_DSI_DMA_LEN\|REG_DSI_CMD_DMA_CTRL\|REG_DSI_DMA_BASE\|REG_DSI_DMA_CMD_OFFSET' "$F" | head -12
