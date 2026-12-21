#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
V4=$W/external/v4l2_codec2
echo "=== EncodeComponent.cpp 875-920 ==="
sed -n '875,920p' "$V4/components/EncodeComponent.cpp"
echo "=== EncodeComponent.cpp mExtractCSD & configure ==="
grep -n -C 5 'mExtractCSD\|extractCSD\|configure(' "$V4/components/EncodeComponent.cpp" | head -n 45
echo "=== EncodeInterface.cpp 290-350 ==="
sed -n '290,350p' "$V4/components/EncodeInterface.cpp"
echo "=== V4L2Encoder.cpp 595-645 ==="
sed -n '595,645p' "$V4/v4l2/V4L2Encoder.cpp"
echo "=== common/EncodeHelpers.cpp (if exists) ==="
head -n 100 "$V4/common/EncodeHelpers.cpp" 2>/dev/null || ls "$V4/common/"
