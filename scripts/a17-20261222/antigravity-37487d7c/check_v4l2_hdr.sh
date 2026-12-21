#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v4l2_hdr_check.txt
{
echo "=== v4l2_codec2 patches in /var/tmp ==="
ls -la /var/tmp/v06* /var/tmp/v06*/in 2>/dev/null || true
echo "=== V4L2Decoder.cpp format selection ==="
grep -rn -C 8 "Selected driver default output format\|V4L2_PIX_FMT_\|P010\|TP10\|NV12_10B\|10bit\|10Bit\|raw\.color\|HdrStatic\|HdrDynamic" "$W/external/v4l2_codec2/components/" "$W/external/v4l2_codec2/v4l2/" | head -n 120
echo "=== venus vdec.c output formats (ACK 6.18.65) ==="
grep -rn -C 5 "P010\|NV12\|TP10\|V4L2_PIX_FMT_HEVC\|10_BIT\|BIT_DEPTH" /root/ack61865/drivers/media/platform/qcom/venus/vdec.c /root/ack61865/drivers/media/platform/qcom/venus/helpers.c 2>/dev/null | head -n 80
} > "$OUT" 2>&1
wc -l "$OUT"
