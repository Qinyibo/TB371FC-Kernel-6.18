#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== V4L2Decoder.cpp 655-735 ==="
nl -ba "$W/external/v4l2_codec2/components/V4L2Decoder.cpp" | sed -n '655,735p'
echo "=== venus vdec.c 1500-1545 ==="
nl -ba /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | sed -n '1500,1545p'
echo "=== venus vdec.c format negotiation / VIDC_BITDEPTH_10 ==="
grep -n -C 8 "VIDC_BITDEPTH_10\|P010\|vdec_output_conf" /root/ack61865/drivers/media/platform/qcom/venus/vdec.c | head -n 55
echo "=== V16 build log ==="
tail -n 12 /var/tmp/v16-jdsp-37487d7c/build.log
