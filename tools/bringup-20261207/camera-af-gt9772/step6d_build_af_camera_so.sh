#!/usr/bin/env bash
set -euo pipefail

SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
NDK_CXX=/var/tmp/tb371fc-front-ndk.fRD6zA/bin/aarch64-linux-android34-clang++
WORK=/var/tmp/tb371fc-af-hal-build
rm -rf "$WORK"
mkdir -p "$WORK/src" "$WORK/abi/tb371fc-work"

# Extract exact ef97d2f camera sources & repro/include
git -C /mnt/d/TB371FC-Kernel-Evolution archive ef97d2f tools/camera/s5k4h7-rawcal tools/camera/hi1339-rawcal tools/camera/repro/include | tar -x -C "$WORK/src"

ln -s "$SCRATCH/elish-ref" "$WORK/abi/elish-reference"
ln -s "$WORK/src/tools/camera/repro/include" "$WORK/abi/tb371fc-work/include"
cp "$SCRATCH/vndk30/libcamera_metadata.so" "$WORK/abi/libcamera_metadata.so"
cp "$SCRATCH/vndk30/libcutils.so" "$WORK/abi/libcutils.so"

export ANDROID_CXX="$NDK_CXX"
export ABI_ROOT="$WORK/abi"

bash "$WORK/src/tools/camera/s5k4h7-rawcal/build.sh" "$SCRATCH/camera-dual-rear-color.qcom.so"
ls -lh "$SCRATCH/camera-dual-rear-color.qcom.so"
strings "$SCRATCH/camera-dual-rear-color.qcom.so" | grep -m 5 TB371FC_GT9772
