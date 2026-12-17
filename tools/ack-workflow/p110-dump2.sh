#!/usr/bin/env bash
set -u
F=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/dsi/dsi_host.c
echo "=== xfer_prepare mentions ==="
grep -n 'xfer_prepare\|xfer_commit\|xfer_unprepare' "$F" | head
echo
echo "=== the block that calls pm_runtime_get_sync + set_rate + clk_enable ==="
n=$(grep -n 'dsi_link_clk_enable(msm_host)' "$F" | head -1 | cut -d: -f1)
echo "clk_enable call at $n"
awk -v s="$((n-45))" -v e="$((n+25))" 'NR>=s && NR<=e {print NR": "$0}' "$F"
