#!/bin/sh
set -u
echo "=== venus/vdec.c 1470-1580 ==="
nl -ba /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | sed -n '1470,1580p'
echo "=== venus/vdec.c vdec_g_fmt / vdec_s_fmt / vdec_try_fmt_common ==="
grep -n -A 35 "static int vdec_g_fmt(" /root/ack61865/drivers/media/platform/qcom/venus/vdec.c
echo "=== venus/vdec.c vdec_queue_setup / VIDIOC_DQEVENT ==="
grep -n -C 8 "V4L2_EVENT_SOURCE_CHANGE\|vdec_event_change\|vdec_buf_done" /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | head -n 55
