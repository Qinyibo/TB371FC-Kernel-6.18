#!/usr/bin/env bash
set -euo pipefail

baseline=$(realpath "${1:?supply the test-022 kernel build directory}")
run=${2:?supply a new ext4 build directory}
source=$baseline/source
mkdir "$run"
run=$(realpath "$run")
mkdir "$run/out"
cp -- "$baseline/out/.config" "$run/out/.config"
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
"$source/scripts/config" --file "$run/out/.config" -e CSD_LOCK_WAIT_DEBUG
make -C "$source" O="$run/out" olddefconfig
"$source/scripts/diffconfig" "$baseline/out/.config" "$run/out/.config" > "$run/config.diff"
grep -Fx 'CONFIG_CSD_LOCK_WAIT_DEBUG=y' "$run/out/.config"
cat "$run/config.diff"
make -C "$source" O="$run/out" -j"$(nproc)" Image
cd "$run/out"
llvm-nm vmlinux | grep -E ' csdlock_debug$| csd_lock_wait_toolong$'
sha256sum .config arch/arm64/boot/Image > android-image.sha256
cat android-image.sha256
