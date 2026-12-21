#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
K=/root/ack61865/drivers/media/platform/qcom/venus
echo "=== V4L2Decoder.cpp 200-320 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '200,320p'
echo "=== V4L2Decoder.cpp 441-610 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '441,610p'
echo "=== V4L2Decoder.cpp 611-745 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '611,745p'
echo "=== venus/vdec.c vdec_open / vdec_try_fmt_common / vdec_s_fmt ==="
grep -n -C 2 "128\|default\|vdec_open\|inst->width\|inst->height\|inst->bit_depth\|VIDC_BITDEPTH\|VENUS_FMT_P010\|P010\|vdec_s_fmt" "$K/vdec.c" | head -n 90
echo "=== venus hfi_msgs.c ev_data bit_depth / sufficient / width ==="
grep -n -C 6 "bit_depth\|sufficient\|EVT_SYS_EVENT_CHANGE\|event_seq_changed" "$K/hfi_msgs.c" "$K/hfi_cmds.c" "$K/vdec.c" | head -n 90
echo "=== v4l2_codec2 P010 / NV12 / Selected driver default ==="
grep -rn "Selected driver default\|P010\|V4L2_PIX_FMT_P010\|waitForDRC\|changeResolution" "$V/" | head -n 40
