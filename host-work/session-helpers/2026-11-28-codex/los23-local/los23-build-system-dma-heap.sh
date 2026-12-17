#!/usr/bin/env bash
set -euo pipefail

helper=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source=$(realpath "${1:?supply the test-070 kernel source tree}")
config=$(realpath "${2:?supply the archived test-064 kernel.config}")
run=${3:?supply a new ext4 build directory}
printf '%s  %s\n' 975e7b4fbf392f23b4b9bbd028dd637cde925faffd9120d19bc95fcd3e0af074 "$config" | sha256sum -c -
mkdir -- "$run"
run=$(realpath "$run")
mkdir -- "$run/source" "$run/out"
cp -al -- "$source/." "$run/source/"
if [ -f "$run/source/.git" ]; then unlink "$run/source/.git"; fi

# Keep the stable mainline DRM name in the heap comparison.
msm=drivers/gpu/drm/msm/msm_drv.c
candidate=$(mktemp "$run/msm_drv.XXXXXXXX")
patch --batch --reverse --fuzz=0 -p1 -d "$run/source" -o "$candidate" \
    < "$helper/test-070-drm-name-diagnostic.patch"
chmod --reference="$source/$msm" "$candidate"
mv -- "$candidate" "$run/source/$msm"

install -m 0644 "$config" "$run/out/.config"
"$run/source/scripts/config" --file "$run/out/.config" \
    --enable DMABUF_HEAPS --enable DMABUF_HEAPS_SYSTEM --disable DMABUF_HEAPS_CMA
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$run/source" O="$run/out" olddefconfig
"$run/source/scripts/diffconfig" "$config" "$run/out/.config" > "$run/config.diff"
cat "$run/config.diff"
python3 - "$run/config.diff" <<'PY'
from pathlib import Path
import sys

actual = {line.strip() for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()}
expected = {
    "DMABUF_HEAPS n -> y",
    "+DMABUF_HEAPS_CMA n",
    "+DMABUF_HEAPS_SYSTEM y",
    "+TEE_DMABUF_HEAPS y",
    "+OPTEE_STATIC_PROTMEM_POOL y",
}
if actual != expected:
    raise SystemExit(f"Unexpected kernel configuration changes: {actual}")
PY

modules=(
    drivers/mmc/host/sdhci-msm.ko
    drivers/video/backlight/tb371fc-ktz8866.ko
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko
)
make -C "$run/source" O="$run/out" -j"${TB371FC_KERNEL_JOBS:-$(nproc)}" Image "${modules[@]}"
cd "$run/out"
test -s Module.symvers
for module in "${modules[@]}"; do
    test -s "$module"
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = "$(cat include/config/kernel.release)"
done
sha256sum .config arch/arm64/boot/Image > android-image.sha256
sha256sum "${modules[@]}" Module.symvers > android-modules.sha256
cat android-image.sha256 android-modules.sha256
