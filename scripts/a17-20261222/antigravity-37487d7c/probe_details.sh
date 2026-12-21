#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. EffectConfig.cpp / EffectFactory.cpp soundfx paths ==="
grep -n -C 8 -E "SOUND_FX_PATH|dlopen|library|soundfx|/vendor" "$W/hardware/interfaces/audio/aidl/default/EffectConfig.cpp" "$W/hardware/interfaces/audio/aidl/default/EffectFactory.cpp" | head -n 90 || true
echo "=== 2. device/lenovo/tb371fc/audio/audio.mk & Android.bp ==="
cat "$W/device/lenovo/tb371fc/audio/audio.mk"
echo "---"
cat "$W/device/lenovo/tb371fc/audio/Android.bp"
echo "--- apex/com.android.hardware.audio/Android.bp ---"
cat "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio/Android.bp" 2>/dev/null || ls -la "$W/hardware/interfaces/audio/aidl/default/apex/com.android.hardware.audio"
echo "=== 3. tonemap.h & tonemap.cpp ST2094-40 ==="
grep -n -C 6 -iE "2094|hdr10|dynamic|metadata|max_luma|smpte" "$W/frameworks/native/libs/tonemap/include/tonemap/tonemap.h" "$W/frameworks/native/libs/tonemap/tonemap.cpp" | head -n 90 || true
echo "=== 4. device/lenovo/tb371fc/venus/Android.bp & a17-v4l2.patch summary ==="
cat "$W/device/lenovo/tb371fc/venus/Android.bp"
echo "--- a17-v4l2.patch diffstat ---"
grep "^diff --git" "$W/device/lenovo/tb371fc/venus/a17-v4l2.patch" || true
echo "=== 5. Check external/v4l2_codec2 DecodeComponent / DecodeInterface ==="
ls -la "$W/external/v4l2_codec2/components" "$W/external/v4l2_codec2/v4l2"
echo "=== 6. Check StreamAlsaNonBlock in hw/interfaces/audio/aidl ==="
find "$W/hardware/interfaces/audio/aidl" "$W/device/lenovo/tb371fc" -iname "*StreamAlsa*" -o -iname "*SpeakerLayout*" 2>/dev/null || true
