#!/usr/bin/env bash
# Offline userspace build; never talks to a device.
set -euo pipefail
if [[ $# -ne 3 ]]; then
  echo "Usage: ANDROID_CXX=/.../aarch64-linux-android34-clang++ bash $0 ELISH_CHECKOUT VNDK_LIB_DIR OUTPUT_DIR" >&2
  exit 2
fi
: "${ANDROID_CXX:?set Android arm64 API 34 clang++}"
camera="$(cd "$(dirname "$0")/.." && pwd)"
elish="$(cd "$1" && pwd)"
libs="$(cd "$2" && pwd)"
mkdir -p "$3"; out="$(cd "$3" && pwd)"
ref="$elish/src/elish618_camera_hal.cpp"
echo "804eef82310ad26672ecd617d6acb8092766b1a7fafe3431b2d0bfe7a0624ea0  $ref" | sha256sum -c -
for f in libcamera_metadata.so libcutils.so; do
  test -s "$libs/$f" || { echo "Missing $libs/$f (target VNDK 30 arm64, not host libraries)" >&2; exit 3; }
done
abi="$(mktemp -d)"
trap 'rm -rf -- "$abi"' EXIT
mkdir "$abi/tb371fc-work"
ln -s "$elish" "$abi/elish-reference"
ln -s "$camera/repro/include" "$abi/tb371fc-work/include"
ln -s "$libs/libcamera_metadata.so" "$libs/libcutils.so" "$abi/"
export ABI_ROOT="$abi"
python3 "$camera/hi1339-rawcal/fit_check.py"
(cd "$camera/s5k4h7-rawcal" && python3 fit_rear.py)
bash "$camera/hi1339-rawcal/build.sh" "$out/camera-front-baseline.qcom.so"
bash "$camera/s5k4h7-rawcal/build.sh" "$out/camera-dual-rear-color.qcom.so"
(cd "$out" && sha256sum camera-front-baseline.qcom.so camera-dual-rear-color.qcom.so > SHA256SUMS)
