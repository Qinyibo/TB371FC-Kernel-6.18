#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. HEVCNalParser.h & .cpp ==="
cat "$W/external/v4l2_codec2/common/include/v4l2_codec2/common/HEVCNalParser.h"
echo "--- HEVCNalParser.cpp ---"
cat "$W/external/v4l2_codec2/common/HEVCNalParser.cpp"
echo "=== 2. DecodeInterface.cpp lines 155-235 & 440-520 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeInterface.cpp" | sed -n '155,235p;440,520p'
echo "=== 3. Check tfa98xx supported formats in kernel/source ==="
grep -rn -iE "SNDRV_PCM_FMTBIT|tfa98xx_dai" /root/ack-net.A9YKhA/build/src /mnt/e/TB371FC-Repair-1219/TB371FC-Kernel-Evolution 2>/dev/null | head -n 30 || true
echo "=== 4. Check existing soundfx Android.bp in A17 audio aidl (e.g. extension/Android.bp) ==="
cat "$W/hardware/interfaces/audio/aidl/default/extension/Android.bp"
echo "--- extensionEffect.cpp head ---"
ls -la "$W/hardware/interfaces/audio/aidl/default/extension"
echo "=== 5. Check audio_effects_config.xml kUuidNameTypeMap in system/media ==="
grep -rn -A 30 "kUuidNameTypeMap" "$W/hardware/interfaces/audio/aidl/default" "$W/frameworks/av/media" "$W/system/media" 2>/dev/null | head -n 45 || true
