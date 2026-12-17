#!/usr/bin/env bash
set -euo pipefail

SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
NDK_CXX=/var/tmp/tb371fc-front-ndk.fRD6zA/bin/aarch64-linux-android34-clang++
WORK=/var/tmp/tb371fc-af-torch-hal-build
rm -rf "$WORK"
mkdir -p "$WORK/src" "$WORK/abi/tb371fc-work"

git -C /mnt/d/TB371FC-Kernel-Evolution archive ef97d2f tools/camera/s5k4h7-rawcal tools/camera/hi1339-rawcal tools/camera/repro/include | tar -x -C "$WORK/src"
patch -d "$WORK/src" -p1 < /mnt/d/capture/TB371FC-A16-TORCH-OFFLINE/torch-hal-conditional.patch

# Apply v2 safety fix: verify endpoint & always attempt OFF write even if initial read fails
python3 - "$WORK/src/tools/camera/s5k4h7-rawcal/tb371fc_camera_provider_rear_color.cpp" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = '''static int set_torch_state(bool enabled) {
    int state = read_torch_state();
    if (state < 0) return state;
    if (state == (int)enabled) return 0;'''
new = '''static int set_torch_state(bool enabled) {
    char node[4096];
    if (!realpath(kTorchOfNode, node) || strcmp(node, kTorchExpectedNode) != 0)
        return -ENODEV;
    int state = read_torch_state();
    if (enabled && state < 0) return state;
    if (state == (int)enabled) return 0;'''
assert old in s, "set_torch_state pattern not found"
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print("Patched set_torch_state v2 cleanly")
PY

ln -s "$SCRATCH/elish-ref" "$WORK/abi/elish-reference"
ln -s "$WORK/src/tools/camera/repro/include" "$WORK/abi/tb371fc-work/include"
cp "$SCRATCH/vndk30/libcamera_metadata.so" "$WORK/abi/libcamera_metadata.so"
cp "$SCRATCH/vndk30/libcutils.so" "$WORK/abi/libcutils.so"

export ANDROID_CXX="$NDK_CXX"
export ABI_ROOT="$WORK/abi"

bash "$WORK/src/tools/camera/s5k4h7-rawcal/build.sh" "$SCRATCH/camera-af-torch.qcom.so"
ls -lh "$SCRATCH/camera-af-torch.qcom.so"
sha256sum "$SCRATCH/camera-af-torch.qcom.so"
strings "$SCRATCH/camera-af-torch.qcom.so" | grep -m 3 tb371fc_torch_sync
