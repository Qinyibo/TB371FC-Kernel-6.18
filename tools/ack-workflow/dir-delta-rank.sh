#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
for d in drivers/clk/qcom drivers/interconnect drivers/pmdomain/qcom drivers/soc/qcom \
         drivers/iommu/arm drivers/gpu/drm/msm/dsi drivers/gpu/drm/msm/disp/dpu1; do
    echo "######## $d ########"
    find "$ACK/$d" \( -name '*.c' -o -name '*.h' \) 2>/dev/null | LC_ALL=C sort | while read -r f; do
        rel=${f#"$ACK/"}
        g="$OUR/$rel"
        [ -f "$g" ] || { echo "ONLY-IN-ACK  $rel"; continue; }
        n=$(diff -u "$f" "$g" 2>/dev/null | grep -cE '^[+-][^+-]')
        [ "$n" -gt 0 ] && printf '%5d  %s\n' "$n" "$rel"
    done | sort -rn | head -12
    echo
done
