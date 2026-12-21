#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2/v4l2/V4L2Decoder.cpp
K=/root/ack61865/drivers/media/platform/qcom/venus
echo "=== V4L2Decoder.cpp 540-655 ==="
nl -ba "$V" | sed -n '540,655p'
echo "=== V4L2Decoder.cpp 30-80 (waitForDRC) ==="
nl -ba "$V" | sed -n '30,80p'
echo "=== venus/vdec.c vdec_open width/height & vdec_stop_streaming ==="
grep -n -A 25 "static int vdec_open(" "$K/vdec.c"
grep -n -A 25 "static void vdec_stop_streaming(" "$K/vdec.c"
echo "=== venus/vdec.c vdec_try_fmt_common 170-245 ==="
nl -ba "$K/vdec.c" | sed -n '170,245p'
echo "=== hfi_msgs.c seq_changed ==="
grep -n -C 10 "event_seq_changed\|ev_data\.bit_depth" "$K/hfi_msgs.c"
