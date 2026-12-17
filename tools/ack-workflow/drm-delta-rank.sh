#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== per-file changed-line counts under drm/msm (ACK vs OURS) ==="
cd "$ACK/drivers/gpu/drm/msm" || exit 1
find . -name '*.c' -o -name '*.h' | LC_ALL=C sort | while read -r f; do
    g=$(printf '%s/drivers/gpu/drm/msm/%s' "$OUR" "$f")
    [ -f "$g" ] || { echo "ONLY-IN-ACK $f"; continue; }
    n=$(diff -u "$ACK/drivers/gpu/drm/msm/$f" "$g" 2>/dev/null | grep -cE '^[+-][^+-]')
    [ "$n" -gt 0 ] && printf '%4d  %s\n' "$n" "$f"
done | sort -rn | head -25
