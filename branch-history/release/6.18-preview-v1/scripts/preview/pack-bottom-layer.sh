#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 3 ]]; then
    echo "Usage: $0 WORK_DIR KERNEL_OUTPUT_DIR OUTPUT_DIR" >&2
    exit 2
fi

root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
work=$(mkdir -p -- "$1" && cd -- "$1" && pwd)
kernel_out=$(cd -- "$2" && pwd)
output=$(mkdir -p -- "$3" && cd -- "$3" && pwd)

for required in \
    "$work/vendor-pack/tree" \
    "$work/toolchain/linux-x86/clang-r596125/bin" \
    "$work/tools/mkbootimg" \
    "$work/inputs/recovery-a-full-rollback.img" \
    "$work/base-payload/initramfs.cpio.gz" \
    "$work/sysroot/usr/bin/busybox"; do
    [[ -e "$required" ]] || { echo "Missing bottom-layer input: $required" >&2; exit 1; }
done

[[ -e "$kernel_out/arch/arm64/boot/Image" ]] || {
    echo "Kernel output is missing Image: $kernel_out" >&2
    exit 1
}

formal_dtb="$kernel_out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-ufs.dtb"
[[ -e "$formal_dtb" ]] || {
    echo "Kernel output is missing formal UFS DTB: $formal_dtb" >&2
    exit 1
}

if [[ ! -e "$kernel_out/arch/arm64/boot/Image.gz" ]]; then
    gzip -n -c "$kernel_out/arch/arm64/boot/Image" > "$kernel_out/arch/arm64/boot/Image.gz"
fi

mkdir -p "$work/ufs-pack"
rm -rf "$work/out"
ln -sfn "$root" "$work/repo"
ln -sfn "$kernel_out" "$work/out"

TB371FC_WORK="$work" \
TB371FC_FORMAL_DTB="$formal_dtb" \
    "$root/scripts/los23/native/pack-ack618-ufs-cloud.sh"

latest=$(readlink "$work/ufs-pack/latest")
cp -a "$latest/transfer/." "$output/"
(cd "$output" && sha256sum -- * > SHA256SUMS)
printf 'Bottom-layer package staged at %s\n' "$output"
