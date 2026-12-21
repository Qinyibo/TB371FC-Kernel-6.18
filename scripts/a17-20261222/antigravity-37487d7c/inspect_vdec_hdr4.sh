#!/bin/sh
set -u
V=/var/tmp/role47-01a293b9/ubuntu/work/external/v4l2_codec2
K=/root/ack61865/drivers/media/platform/qcom/venus
echo "=== V4L2Decoder.cpp 740-880 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '740,880p'
echo "=== V4L2Decoder::Create callers ==="
grep -rn -C 6 "V4L2Decoder::Create" "$V/"
echo "=== V4L2Decoder.cpp 270-360 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '270,360p'
echo "=== V4L2Decoder.cpp flush 455-545 ==="
nl -ba "$V/v4l2/V4L2Decoder.cpp" | sed -n '455,545p'
echo "=== HEVCNalParser locateIDR ==="
cat "$V/common/HEVCNalParser.cpp" | head -n 90
echo "=== vdec_g_ctrl V4L2_CID_MIN_BUFFERS_FOR_CAPTURE ==="
grep -n -C 8 "MIN_BUFFERS_FOR_CAPTURE\|vdec_event_change" "$K/vdec.c" "$K/vdec_ctrls.c" 2>/dev/null
echo "=== hfi_helper.h HFI_PROPERTY_PARAM_FRAME_SIZE / BITDEPTH ==="
grep -n -C 3 "struct hfi_framesize\|struct hfi_bit_depth\|struct hfi_colour_space\|struct hfi_dpb_counts" "$K/hfi_helper.h"
echo "=== git log / diff in external/v4l2_codec2 ==="
ls -la "$V"
