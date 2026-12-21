#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. EffectImpl.h ==="
grep -n -C 6 -E "commandImpl|mImplContext|resetBuffer|effectProcessImpl|mContext" "$W/hardware/interfaces/audio/aidl/default/include/effect-impl/EffectImpl.h" || true
echo "=== 2. extension/Android.bp ==="
cat "$W/hardware/interfaces/audio/aidl/default/extension/Android.bp"
echo "=== 3. EffectConfig.cpp parseEffect ==="
nl -ba "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" | sed -n '155,215p'
echo "=== 4. libaudiohal DefaultExtension ==="
grep -rn -C 5 "DefaultExtension\|vendorEffect" "$W/frameworks/av/media/libaudiohal" 2>/dev/null | head -n 45 || true
echo "=== 5. DecodeInterface.cpp 440-560 ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeInterface.cpp" | sed -n '440,560p'
echo "=== 6. DecodeComponent.cpp onWorkDone / metadata ==="
grep -n -C 6 -E "HdrStatic|C2StreamHdr|reportWork|createOutputBuffer|mPendingWorks" "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | head -n 65 || true
echo "=== 7. libv4l2_codec2_v4l2 Android.bp ==="
cat "$W/external/v4l2_codec2/v4l2/Android.bp"
echo "=== 8. Check DisplayDeviceConfig hdrBrightnessData ==="
grep -rn -C 6 "hdrBrightnessData" "$W/frameworks/base/services/core/java/com/android/server/display/DisplayDeviceConfig.java" 2>/dev/null | head -n 30 || true
