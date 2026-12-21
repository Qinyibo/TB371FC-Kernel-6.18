#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
K=/root/ack61865/drivers/media/platform/qcom/venus
echo "=== V4L2Decoder.cpp getNumOutputBuffers / getVisibleRect / mMinNumOutputBuffers ==="
grep -n -C 12 "getNumOutputBuffers\|getVisibleRect\|mMinNumOutputBuffers\|kNumExtraOutputBuffers\|V4L2_EVENT_SOURCE_CHANGE" "$V/v4l2/V4L2Decoder.cpp" | head -n 90
echo "=== V4L2Decoder.cpp start() / 130-200 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '130,200p'
echo "=== V4L2DecodeComponent.cpp where minNumOutputBuffers is passed ==="
grep -rn -C 5 "V4L2Decoder::Create\|flush(" "$V/components/" "$V/v4l2/" | head -n 55
echo "=== venus/vdec.c vdec_inst_init / frame_width_min ==="
grep -n -A 15 "static void vdec_inst_init\|static u32 frame_width_min\|static u32 frame_height_min" "$K/vdec.c" "$K/helpers.c" "$K/core.h" 2>/dev/null || true
echo "=== venus/vdec.c vdec_start_streaming / vdec_try_fmt / vdec_s_fmt ==="
grep -n -C 4 "VENUS_DEC_STATE_SEEK\|VENUS_DEC_STATE_CAPTURE_SETUP\|v4l2_event_queue_fh" "$K/vdec.c"
echo "=== hfi_parser.c or hfi_cmds.c 128 ==="
grep -rn -C 2 "128" "$K/" | head -n 30
