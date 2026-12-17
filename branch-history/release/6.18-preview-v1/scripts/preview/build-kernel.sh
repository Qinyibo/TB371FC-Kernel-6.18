#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "Usage: $0 OUTPUT_DIR CLANG_BIN FIRMWARE_DIR" >&2
    exit 2
fi
root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(mkdir -p -- "$1" && cd -- "$1" && pwd)
clang_bin=$(cd -- "$2" && pwd)
firmware=$(cd -- "$3" && pwd)
export PATH="$clang_bin:$PATH"
(cd -- "$firmware" && sha256sum -c "$root/docs/preview/embedded-firmware.sha256")
make -C "$root/kernel" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 tb371fc_defconfig
"$root/kernel/scripts/config" --file "$out/.config" --set-str EXTRA_FIRMWARE_DIR "$firmware"
jobs=${BUILD_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)}
make -C "$root/kernel" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j "$jobs" \
    Image modules qcom/sm8250-lenovo-tb371fc-ufs.dtb qcom/sm8250-lenovo-tb371fc-ordinary.dtbo
(
    cd -- "$out"
    sha256sum .config Module.symvers arch/arm64/boot/Image \
        arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-{ufs.dtb,ordinary.dtbo}
    find . -type f -name '*.ko' -print0 | sort -z | xargs -0 -r sha256sum
) > "$out/SHA256SUMS"
