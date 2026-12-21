#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== EffectConfig.cpp lines 1-45 and 95-160 ==="
nl -ba "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" | sed -n '1,45p;95,160p'
echo "=== EffectConfig.h ==="
cat "$W/hardware/interfaces/audio/aidl/default/include/effectFactory-impl/EffectConfig.h"
echo "=== tonemap.cpp SMPTE / 2094 / hdr ==="
grep -n -C 5 -iE "2094|hdr10|dynamic|metadata|smpte|bt2020|pq|hlg|st2086" "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 90 || true
echo "=== Check Codec2 C2StreamHdrDynamicMetadataInfo in frameworks/av ==="
grep -rn "C2StreamHdrDynamicMetadataInfo" "$W/frameworks/av/media/codec2" 2>/dev/null | head -n 25 || true
echo "=== Check tb371fc/audio/audio.mk + EffectConfig vendor search ==="
cat "$W/device/lenovo/tb371fc/audio/audio.mk"
echo "---"
cat "$W/hardware/interfaces/audio/aidl/default/EffectFactory.cpp" | grep -n -C 8 -E "kUuidNameTypeMap|loadEffectLibrary|dlopen|createEffect" | head -n 60 || true
