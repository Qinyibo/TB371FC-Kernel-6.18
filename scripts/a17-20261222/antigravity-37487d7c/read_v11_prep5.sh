#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== V4L2Encoder.h ==="
tail -n 65 "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h"
echo "=== V4L2Encoder.cpp keyframe/force ==="
grep -n -C 5 'FORCE_KEY_FRAME\|mKeyFrameCounter\|isH264Profile\|mCachedSPS' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== V4L2Device.h lines 348-370 ==="
sed -n '348,370p' "$V4/v4l2/include/v4l2_codec2/v4l2/V4L2Device.h"
echo "=== EncodeInterface.cpp lines 210-255 ==="
sed -n '210,255p' "$V4/components/EncodeInterface.cpp"
echo "=== HEVCNalParser.cpp type() ==="
head -n 60 "$V4/common/HEVCNalParser.cpp"
echo "=== V4L2ComponentFactory createEncodeInterface ==="
grep -n -A 25 'createEncodeInterface' "$V4/v4l2/V4L2ComponentFactory.cpp"
echo "=== Check V08 media_codecs_c2.xml path ==="
V10=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-7dc65a78.img
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/xmlchk.XXXXXX)
trap 'cd /; umount "$TMP/v" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$V10" "$TMP/v"
find "$TMP/v/etc" -name '*media_codecs*'
cat "$TMP/v/etc/media_codecs_c2.xml" 2>/dev/null || true
