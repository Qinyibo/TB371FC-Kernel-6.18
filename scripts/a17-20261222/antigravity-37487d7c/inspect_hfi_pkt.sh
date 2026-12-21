#!/bin/sh
set -u
K=/root/ack61865/drivers/media/platform/qcom/venus
echo "=== HFI_EVENT_DATA_SEQUENCE_CHANGED / HFI_HEVC_LEVEL ==="
grep -n -C 3 "HFI_EVENT_DATA_SEQUENCE_CHANGED\|HFI_HEVC_LEVEL\|HFI_HEVC_PROFILE\|HFI_MSG_EVENT_NOTIFY" "$K/hfi_helper.h" "$K/hfi_msgs.h"
echo "=== struct hfi_msg_event_notify_pkt ==="
grep -n -A 12 "struct hfi_msg_event_notify_pkt" "$K/hfi_msgs.h"
echo "=== hfi_process_msg_packet ==="
grep -n -A 35 "hfi_process_msg_packet(" "$K/hfi_msgs.c"
echo "=== vdec_event_notify + hfi_process_msg_packet event dispatch ==="
grep -n -A 30 "static void hfi_event_notify(" "$K/hfi_msgs.c"
echo "=== vdec_start_output / vdec_s_fmt / vdec_set_properties ==="
grep -n -C 6 "HFI_PROPERTY_PARAM_VDEC_ENABLE_SUFFICIENT_SEQCHANGE_EVENT\|HFI_PROPERTY_PARAM_WORK_MODE\|VDEC_CONCEAL\|VDEC_PIXEL_BITDEPTH\|VDEC_FRAME_SIZE" "$K/vdec.c"
