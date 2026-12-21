#!/bin/sh
set -u
echo "=== UPTIME / NOW ==="
cat /proc/uptime; date
echo "=== V4L2/CODEC/BILI LOGS 00:39:54+ ==="
logcat -d -t 10000 | awk '$2 >= "00:39:54.000"' | grep -iE "V4L2|595|venus|CCodec|MediaCodec|hevc|P010|NV12|error|fail|timeout|exception|hdr|pq|Surface|gralloc|minigbm|ijk|biliplayer|retry|buffering" | head -n 140 || true
echo "=== V4L2DEC / MEDIA.C2 THREADS ==="
dumpsys media.resource_manager | head -n 25 || true
echo "=== RECENT DMESG ==="
dmesg | tail -n 30 || true
