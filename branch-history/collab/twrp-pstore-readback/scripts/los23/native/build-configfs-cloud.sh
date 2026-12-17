#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
baseline=$(realpath "${1:?supply an existing build-csd-cloud.sh directory}")
result=${2:?supply a new output directory}
source=$baseline/source
out=$baseline/out
patch_file=$project/patches/archive/2026-11-30/configfs-android-udc-none.patch
nbd=${TB371FC_BUILTIN_NBD:-0}
tianma=${TB371FC_BUILTIN_TIANMA:-0}
drm_patch=${TB371FC_DRM_NAME_PATCH:-0}
patches=("$patch_file")
if [ "$drm_patch" = 1 ]; then
    patches+=("$project/patches/archive/2026-11-29/test-070-drm-name-diagnostic.patch")
fi

(cd "$out"; sha256sum -c android-image.sha256)
grep -Fx 'CONFIG_USB_CONFIGFS=y' "$out/.config"
git -C "$source" apply --check --unidiff-zero "${patches[@]}"
mkdir "$result"
result=$(realpath "$result")
cp "$out/.config" "$result/baseline.config"
cp "$out/arch/arm64/boot/Image" "$result/baseline.Image"
if [ "$nbd" = 1 ] || [ "$tianma" = 1 ]; then
    cp -a --reflink=auto "$out" "$result/out"
    out=$result/out
fi
if [ "$nbd" = 1 ]; then
    "$source/scripts/config" --file "$out/.config" -e BLK_DEV_NBD
fi
if [ "$tianma" = 1 ]; then
    "$source/scripts/config" --file "$out/.config" -e DRM_PANEL_NOVATEK_NT36523 -e BACKLIGHT_TB371FC_KTZ8866
fi
cp "$out/.config" "$result/expected.config"

# The cache is private to this build. Keep its baseline source and Image usable.
restore_baseline() {
    local status=$?
    trap - EXIT
    git -C "$source" apply --reverse --unidiff-zero "${patches[@]}" || status=1
    cp "$result/baseline.Image" "$out/arch/arm64/boot/Image" || status=1
    exit "$status"
}
git -C "$source" apply --unidiff-zero "${patches[@]}"
trap restore_baseline EXIT
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$source" O="$out" -j"${TB371FC_BUILD_JOBS:-40}" Image
diff -u "$result/expected.config" "$out/.config"
cp "$out/.config" "$result/kernel.config"
cp "$out/arch/arm64/boot/Image" "$result/Image"
(cd "$result"; sha256sum kernel.config Image > kernel.sha256)
