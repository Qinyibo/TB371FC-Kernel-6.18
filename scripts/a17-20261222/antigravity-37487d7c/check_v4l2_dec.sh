#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v4l2_dec_check.txt
{
echo "=== find V4L2Decoder ==="
find "$W/external/v4l2_codec2" -name '*Decode*.cpp'
echo "=== grep Selected driver default output format ==="
grep -rn -C 15 "Selected driver default output format" "$W/external/v4l2_codec2"
echo "=== grep P010 / colorimetry in v4l2_codec2 ==="
grep -rn -C 3 -E "P010|colorspace|xfer_func|ycbcr_enc|raw\.color" "$W/external/v4l2_codec2" | head -n 90
echo "=== Display.java isHdr / getSupportedHdrTypes ==="
grep -n -C 8 -E "boolean isHdr\(|getHdrCapabilities\(|getSupportedHdrTypes\(" "$W/frameworks/base/core/java/android/view/Display.java" | head -n 70
} > "$OUT" 2>&1
wc -l "$OUT"
