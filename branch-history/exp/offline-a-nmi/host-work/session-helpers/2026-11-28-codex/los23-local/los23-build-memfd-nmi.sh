#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 2 ]; then
    echo "usage: $0 VERIFIED_076_BUILD NEW_BUILD_DIR" >&2
    exit 2
fi

baseline=$(realpath "$1")
run=$2
source_tree=$baseline/source
(cd "$baseline/out"; sha256sum -c android-image.sha256 android-modules.sha256)
mkdir -- "$run"
run=$(realpath "$run")
out=$run/out
mkdir -- "$out"
install -m 0644 "$baseline/out/.config" "$out/.config"
"$source_tree/scripts/config" --file "$out/.config" \
    --enable ARM64_PSEUDO_NMI \
    --enable HARDLOCKUP_DETECTOR \
    --enable HARDLOCKUP_DETECTOR_PERF \
    --disable HARDLOCKUP_DETECTOR_PREFER_BUDDY \
    --module TEST_LOCKUP

export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
make -C "$source_tree" O="$out" olddefconfig
"$source_tree/scripts/diffconfig" "$baseline/out/.config" "$out/.config" | tee "$run/config.diff"
for symbol in MEMFD_ASHMEM_SHIM ARM64_PSEUDO_NMI HARDLOCKUP_DETECTOR HARDLOCKUP_DETECTOR_PERF; do
    grep -Fx "CONFIG_${symbol}=y" "$out/.config"
done
# Positive control for the hardlockup detector: must be a module, not built-in.
grep -Fx 'CONFIG_TEST_LOCKUP=m' "$out/.config"

modules=(
    lib/test_lockup.ko
    drivers/mmc/host/sdhci-msm.ko
    drivers/video/backlight/tb371fc-ktz8866.ko
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko
)
make -C "$source_tree" O="$out" -j"${TB371FC_KERNEL_JOBS:-8}" Image "${modules[@]}"
cd "$out"
test -s Module.symvers
grep -w memfd_ashmem_shim_ioctl System.map
for module in "${modules[@]}"; do
    test -s "$module"
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = "$(cat include/config/kernel.release)"
done
sha256sum .config arch/arm64/boot/Image > android-image.sha256
sha256sum "${modules[@]}" Module.symvers > android-modules.sha256
cat android-image.sha256 android-modules.sha256
