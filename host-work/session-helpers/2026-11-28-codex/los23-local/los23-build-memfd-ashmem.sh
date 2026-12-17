#!/usr/bin/env bash
set -euo pipefail

test "$#" -eq 2
baseline=$(realpath "$1")
run=$2
helpers=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

(cd "$baseline/out"; sha256sum -c android-image.sha256)
mkdir -- "$run"
run=$(realpath "$run")
mkdir "$run/source" "$run/out"
cp -al -- "$baseline/source/." "$run/source/"
for name in include/linux/shmem_fs.h mm/Kconfig mm/Makefile mm/memfd.c mm/shmem.c; do
    cp -- "$baseline/source/$name" "$run/baseline-file"
    mv -f -- "$run/baseline-file" "$run/source/$name"
done
patch --batch --fuzz=0 -p1 -d "$run/source" < "$helpers/los23-ack-memfd-ashmem.patch"

install -m 0644 "$baseline/out/.config" "$run/out/.config"
"$run/source/scripts/config" --file "$run/out/.config" --enable MEMFD_ASHMEM_SHIM
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$run/source" O="$run/out" olddefconfig
"$run/source/scripts/diffconfig" "$baseline/out/.config" "$run/out/.config" > "$run/config.diff"
diff -u <(printf '%s\n' '+MEMFD_ASHMEM_SHIM y') "$run/config.diff"

modules=(
    drivers/mmc/host/sdhci-msm.ko
    drivers/video/backlight/tb371fc-ktz8866.ko
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko
)
# Compile the touched objects first, before linking the full kernel.
build_jobs=${TB371FC_KERNEL_JOBS:-$(nproc)}
make -C "$run/source" O="$run/out" -j"$build_jobs" mm/memfd.o mm/memfd-ashmem-shim.o mm/shmem.o
make -C "$run/source" O="$run/out" -j"$build_jobs" Image "${modules[@]}"
cd "$run/out"
test -s Module.symvers
grep -w 'memfd_ashmem_shim_ioctl' System.map
for module in "${modules[@]}"; do
    test -s "$module"
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = "$(cat include/config/kernel.release)"
done
sha256sum .config arch/arm64/boot/Image > android-image.sha256
sha256sum "${modules[@]}" Module.symvers > android-modules.sha256
cat android-image.sha256 android-modules.sha256
