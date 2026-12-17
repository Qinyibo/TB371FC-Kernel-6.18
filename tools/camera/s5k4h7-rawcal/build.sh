#!/usr/bin/env bash
set -euo pipefail
# NDK Android API 34 clang++, existing Elish tree/Android 16 headers/target libraries.
: "${ANDROID_CXX:?set to aarch64-linux-android34-clang++}"
: "${ABI_ROOT:?directory with elish-reference/src, tb371fc-work/include and VNDK libs}"
here="$(cd "$(dirname "$0")"; pwd)"
out="${1:-camera-rear-color.qcom.so}"
"$ANDROID_CXX" -std=c++20 -O3 -fPIC -shared -static-libstdc++ \
  -Wl,-z,global -Wl,--exclude-libs,ALL -Wl,-soname,camera.qcom.so -Wl,--no-undefined \
  -I"$ABI_ROOT/elish-reference/src" -I"$ABI_ROOT/tb371fc-work/include" \
  "$here/tb371fc_camera_provider_rear_color.cpp" "$here/../hi1339-rawcal/cros_linear_bridge.cpp" \
  "$here/../hi1339-rawcal/selective_import_init.cpp" -L"$ABI_ROOT" -lcamera_metadata -lcutils -llog -ldl -o "$out"
sha256sum "$out"
