#!/bin/sh
set -u
echo "=== LOGCAT AROUND 00:39:54..00:40:05 ==="
logcat -d -t 8000 | awk '$2 >= "00:39:54.000" && $2 <= "00:40:05.000"' | grep -iE "595|V4L2|venus|CCodec|MediaCodec|hevc|P010|NV12|error|fail|unsupported|fatal|crash|hdr|pq|Surface|gralloc|minigbm" | head -n 120 || true
echo "=== DMESG VENUS/SMMU ==="
dmesg | grep -iE "venus|vidc|smmu|iommu|fault|p010|nv12|error" | tail -n 30 || true
echo "=== CURRENT CODEC STATUS ==="
dumpsys media.resource_manager | head -n 25 || true
