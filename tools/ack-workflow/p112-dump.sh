#!/usr/bin/env bash
set -u
F=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/dsi/dsi_host.c
echo "=== dsi_host_irq ==="
awk '/^static irqreturn_t dsi_host_irq\(/{f=1} f{print NR": "$0} f&&/^}/{exit}' "$F"
echo
echo "=== trigger + wait block in dsi_cmds2buf_tx ==="
n=$(grep -n 'dsi_cmds2buf_tx(struct msm_dsi_host' "$F" | head -1 | cut -d: -f1)
echo "func at $n"
awk -v s="$n" -v e="$((n+95))" 'NR>=s && NR<=e {print NR": "$0}' "$F"
