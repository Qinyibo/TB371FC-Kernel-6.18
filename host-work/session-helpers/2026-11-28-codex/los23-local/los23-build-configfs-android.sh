#!/usr/bin/env bash
set -euo pipefail

helper=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
baseline=$(realpath "${1:?supply the verified baseline output directory}")
run=${2:?supply a new ext4 build directory}
source=$(realpath "$baseline/source")
mkdir "$run"
run=$(realpath "$run")
mkdir "$run/source" "$run/out"
cp -al "$source/." "$run/source/"
if [ -f "$run/source/.git" ]; then unlink "$run/source/.git"; fi
configfs=drivers/usb/gadget/configfs.c
candidate=$(mktemp "$run/configfs.XXXXXXXX")
patch --batch --fuzz=0 -p1 -d "$run/source" -o "$candidate" < "$helper/configfs-android-udc-none.patch"
chmod --reference="$source/$configfs" "$candidate"
mv -- "$candidate" "$run/source/$configfs"
diff -u -- "$source/$configfs" "$run/source/$configfs" > "$run/configfs.diff" || test "$?" = 1
test "$(grep -c '^+[^+]' "$run/configfs.diff")" = 2
test "$(grep -c '^-[^-]' "$run/configfs.diff")" = 1
install -m 0644 "$baseline/.config" "$run/out/.config"
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$run/source" O="$run/out" olddefconfig
cmp "$baseline/.config" "$run/out/.config"
make -C "$run/source" O="$run/out" -j"$(nproc)" Image drivers/mmc/host/sdhci-msm.ko
cd "$run/out"
test -s Module.symvers
test -s drivers/mmc/host/sdhci-msm.ko
test "$(modinfo -F vermagic drivers/mmc/host/sdhci-msm.ko | cut -d ' ' -f1)" = "$(cat include/config/kernel.release)"
if cmp -s "$baseline/arch/arm64/boot/Image" arch/arm64/boot/Image; then
    printf 'Configfs candidate Image should differ from the baseline\n' >&2
    exit 1
fi
sha256sum .config arch/arm64/boot/Image > android-image.sha256
sha256sum drivers/mmc/host/sdhci-msm.ko Module.symvers > android-modules.sha256
cat android-image.sha256 android-modules.sha256
