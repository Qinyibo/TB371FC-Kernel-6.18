#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check exact ST 2094-40 payload format in frameworks/av & dav1d ==="
grep -rn -C 6 "HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40" "$W/frameworks/av/media/codec2" "$W/frameworks/av/media/libstagefright" "$W/external" 2>/dev/null | head -n 60 || true
echo "=== 2. DecodeComponent.cpp lines 480-560 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '480,560p'
echo "=== 3. DecodeComponent.cpp lines 730-860 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '730,860p'
echo "=== 4. DecodeComponent.h ==="
cat "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeComponent.h"
echo "=== 5. DecodeInterface.h ==="
cat "$W/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h"
