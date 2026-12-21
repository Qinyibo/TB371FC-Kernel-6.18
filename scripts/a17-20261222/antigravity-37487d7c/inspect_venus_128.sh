#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
echo "=== V4L2Decoder.cpp 260-320 (after streamon) ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '260,320p'
echo "=== V4L2Decoder.cpp 683-740 (setupOutputFormat) ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '683,740p'
echo "=== venus/vdec.c 1455-1535 (vdec_event_change) ==="
nl -ba /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | sed -n '1455,1535p'
echo "=== venus/vdec.c 180-245 (vdec_try_fmt / default width/height) ==="
grep -n -C 8 "128\|out_width =\|VENUS_FMT_P010\|vdec_event_change" /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | head -n 55
echo "=== Check V4L2Decoder.cpp where coded.pl.profile / HEVC Main10 / flush ==="
grep -n -C 5 "getVideoFrame\|kSupportedOutputFourccs" "$V/v4l2/V4L2Decoder.cpp" "$V/v4l2/V4L2Decoder.h" 2>/dev/null || true
