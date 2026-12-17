#!/usr/bin/env bash
# Rebuild TB371FC out-of-tree hardware fixes for any Android userspace.
# This script only builds kernel modules. It does not load or flash anything.
set -euo pipefail

if [[ $# -ne 3 ]]; then
    echo "Usage: $0 KERNEL_SOURCE PREPARED_KERNEL_OUT OUTPUT_DIR" >&2
    exit 2
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
kernel_src="$(cd "$1" && pwd)"
kernel_out="$(cd "$2" && pwd)"
output_dir="$(mkdir -p "$3" && cd "$3" && pwd)"

: "${ARCH:=arm64}"
: "${LLVM:=1}"
: "${LLVM_IAS:=1}"
: "${JOBS:=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"

test -s "$kernel_out/Module.symvers" || {
    echo "Missing matching kernel Module.symvers: $kernel_out/Module.symvers" >&2
    exit 3
}
test -f "$kernel_out/include/generated/autoconf.h" || {
    echo "Kernel output is not prepared: $kernel_out/include/generated/autoconf.h" >&2
    exit 3
}

mkdir -p "$output_dir"
work_dir="$(mktemp -d)"
trap 'rm -rf -- "$work_dir"' EXIT

build_external() {
    local source="$1" name="$2" extra_header="${3:-}"
    local module_dir="$work_dir/$name"
    mkdir -p "$module_dir"
    cp "$source" "$module_dir/$name.c"
    printf 'obj-m := %s.o\n' "$name" > "$module_dir/Makefile"
    if [[ -n "$extra_header" ]]; then
        cp "$extra_header" "$module_dir/"
    fi
    # An external-module build against this exact prepared output already
    # consumes O=/.../Module.symvers. Passing the same file through
    # KBUILD_EXTRA_SYMBOLS makes modpost read every export twice.
    make -C "$kernel_src" O="$kernel_out" M="$module_dir" \
        ARCH="$ARCH" LLVM="$LLVM" LLVM_IAS="$LLVM_IAS" \
        -j"$JOBS" modules
    cp "$module_dir/$name.ko" "$output_dir/$name.ko"
}

build_optional() {
    local source="$1" name="$2" extra_header="${3:-}"
    if [[ -f "$source" ]]; then
        build_external "$source" "$name" "$extra_header"
    else
        printf 'SKIP optional module %s: source not present at %s\n' "$name" "$source" >&2
    fi
}

build_qs_machine() {
    local source="$1" name="$2"
    local module_dir="$work_dir/$name"
    mkdir -p "$module_dir"
    cp "$source" "$module_dir/$name.c"
    cp "$kernel_src/sound/soc/qcom/qdsp6/q6afe.h" "$module_dir/q6afe.h"
    cp "$kernel_src/sound/soc/qcom/sdw.h" "$module_dir/sdw.h"
    printf 'obj-m := %s.o\n' "$name" > "$module_dir/Makefile"
    make -C "$kernel_src" O="$kernel_out" M="$module_dir" \
        ARCH="$ARCH" LLVM="$LLVM" LLVM_IAS="$LLVM_IAS" \
        -j"$JOBS" modules
    cp "$module_dir/$name.ko" "$output_dir/$name.ko"
}

build_external "$repo_root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_qseecom_compat.c" \
    tb371fc_qseecom_compat
build_external "$repo_root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/sg.c" sg \
    "$kernel_src/drivers/scsi/scsi_logging.h"
build_external "$repo_root/tools/biometrics/goodix-fp/tb371fc_goodix_fp.c" tb371fc_goodix_fp
build_optional "$repo_root/tools/biometrics/goodix-fp/tb371fc_goodix_diag.c" tb371fc_goodix_diag
build_optional "$repo_root/tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c" tb371fc_smb1396_pps
build_optional "$repo_root/tools/bringup-20261207/stylus-ctn730/tb371fc_ctn730.c" tb371fc_ctn730
build_optional "$repo_root/tools/camera/kernel/s5k4h7/s5k4h7.c" s5k4h7
build_optional "$repo_root/tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772.c" tb371fc_gt9772 \
    "$repo_root/tools/camera/rear-focus/stock-ldoc7/af-dtbo.h"
build_optional "$repo_root/tools/camera/kernel/hi1339/hi1339-raw.c" hi1339-raw
if [[ -f "$repo_root/tools/audio/qs/tb371fc_firstcard_listen.c" ]]; then
    build_qs_machine "$repo_root/tools/audio/qs/tb371fc_firstcard_listen.c" tb371fc_firstcard_listen
else
    printf 'SKIP optional module tb371fc_firstcard_listen: source not present at %s\n' \
        "$repo_root/tools/audio/qs/tb371fc_firstcard_listen.c" >&2
fi

build_userspace() {
    local source="$1" name="$2"
    local cc="${CC:-clang}"
    local target="${TARGET:-aarch64-linux-android21}"
    local sysroot="${ANDROID_SYSROOT:-}"
    if [[ -z "$sysroot" || ! -f "$sysroot/usr/include/stdlib.h" ]]; then
        return 1
    fi
    "$cc" --target="$target" --sysroot="$sysroot" -fPIE -pie -Wl,--gc-sections \
        -ffunction-sections -fdata-sections "$source" -ldl -o "$output_dir/$name"
}

km64_source="$repo_root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_km64_hmac_init.c"
if ! build_userspace "$km64_source" tb371fc_km64_hmac_init; then
    prebuilt="${KM64_HMAC_INIT_PREBUILT:-$repo_root/artifacts/resource-recovery-20261212/supplement/runtime/tb371fc_km64_hmac_init}"
    if [[ ! -s "$prebuilt" ]]; then
        echo "Cannot build tb371fc_km64_hmac_init: set ANDROID_SYSROOT or provide KM64_HMAC_INIT_PREBUILT" >&2
        exit 4
    fi
    echo "RESTORE prebuilt userspace tb371fc_km64_hmac_init from $prebuilt" >&2
    cp "$prebuilt" "$output_dir/tb371fc_km64_hmac_init"
fi
chmod 0755 "$output_dir/tb371fc_km64_hmac_init"

if command -v llvm-strip >/dev/null 2>&1; then
    llvm-strip --strip-debug "$output_dir"/*.ko
fi

(cd "$output_dir" && sha256sum *.ko > MODULE-SHA256SUMS && sha256sum tb371fc_km64_hmac_init > USERSPACE-SHA256SUMS)
printf 'Built %s modules in %s\n' "$(find "$output_dir" -maxdepth 1 -name '*.ko' | wc -l | tr -d ' ')" "$output_dir"
