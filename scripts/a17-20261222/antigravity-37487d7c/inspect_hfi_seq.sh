#!/bin/sh
set -u
K=/root/ack61865/drivers/media/platform/qcom/venus
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2/v4l2/V4L2Decoder.cpp
echo "=== hfi_msgs.c 22-185 ==="
nl -ba "$K/hfi_msgs.c" | sed -n '22,185p'
echo "=== vdec.c vdec_inst_init / frame_width_min / vdec_open 1700-1770 ==="
nl -ba "$K/vdec.c" | sed -n '1700,1765p'
grep -n -C 5 "vdec_inst_init\|frame_width_min\|vdec_formats\[" "$K/vdec.c" | head -n 55
echo "=== vdec.c vdec_stop_output / vdec_stop_capture ==="
grep -n -A 25 "static int vdec_stop_output(\|static int vdec_stop_capture(" "$K/vdec.c"
echo "=== V4L2Decoder.cpp 683-715 & 435-456 ==="
nl -ba "$V" | sed -n '683,715p'
echo "---"
nl -ba "$V" | sed -n '435,456p'
