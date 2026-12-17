#!/usr/bin/env bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a

echo "=== 1. the three DSI files ==="
for f in drivers/gpu/drm/msm/dsi/dsi.c \
         drivers/gpu/drm/msm/dsi/dsi_host.c \
         drivers/gpu/drm/msm/dsi/dsi_manager.c; do
    if diff -q "$ACK/$f" "$OUR/$f" >/dev/null 2>&1; then
        echo "IDENTICAL  $f  ($(wc -l < "$ACK/$f") lines)"
    else
        echo "DIFFERENT  $f  ($(diff -u "$ACK/$f" "$OUR/$f" | grep -cE '^[+-][^+-]') changed lines)"
    fi
done

echo
echo "=== 2. whole dsi dir ==="
diff -rq "$ACK/drivers/gpu/drm/msm/dsi" "$OUR/drivers/gpu/drm/msm/dsi" 2>/dev/null | head
echo "(empty above = identical)"

echo
echo "=== 3. common frameworks the DSI path calls ==="
for f in drivers/clk/clk.c \
         drivers/interconnect/core.c \
         drivers/base/power/runtime.c \
         drivers/pmdomain/core.c \
         drivers/regulator/core.c \
         drivers/base/component.c; do
    if [ -f "$ACK/$f" ] && [ -f "$OUR/$f" ]; then
        n=$(diff -u "$ACK/$f" "$OUR/$f" | grep -cE '^[+-][^+-]')
        printf '%5d  %s\n' "$n" "$f"
    else
        echo "MISSING   $f"
    fi
done
