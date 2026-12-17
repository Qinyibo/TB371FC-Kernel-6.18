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

# The pinned configuration provides these as modules. Never silently fall
# back to a second copy from a partial tools/ checkout.
stage_kernel_module() {
    local conf="$1" path="$2" target="${3:-${2##*/}}"
    grep -Fxq "CONFIG_$conf=m" "$kernel_out/.config" || {
        echo "Expected CONFIG_$conf=m for LOS init; check builtin/load policy" >&2
        exit 5
    }
    test -s "$kernel_out/$path" || { echo "Missing $path" >&2; exit 5; }
    cp "$kernel_out/$path" "$output_dir/$target"
}

stage_kernel_module TB371FC_QSEECOM_COMPAT drivers/tee/tb371fc_qseecom_compat.ko
stage_kernel_module INPUT_TB371FC_GOODIX_FP drivers/input/misc/tb371fc_goodix_fp.ko
stage_kernel_module CHARGER_TB371FC_SMB1396 drivers/power/supply/tb371fc_smb1396_pps.ko
stage_kernel_module INPUT_TB371FC_CTN730 drivers/input/misc/tb371fc_ctn730.ko
stage_kernel_module VIDEO_TB371FC_S5K4H7 drivers/media/i2c/s5k4h7.ko
stage_kernel_module VIDEO_TB371FC_GT9772 drivers/media/i2c/tb371fc_gt9772.ko
stage_kernel_module VIDEO_TB371FC_HI1339 drivers/media/i2c/hi1339-raw.ko hi1339_raw.ko
# The generic in-tree TFA module lacks the verified QS and MTP guards.
: "${RESOURCE_ROOT:?restore the private LOS bundle}"
qs="$RESOURCE_ROOT/reference/ack61865/snd-soc-tfa98xx.ko"
python3 "$repo_root/scripts/third-party/check-qs-codec.py" "$qs" "$kernel_out/Module.symvers"

for config in CHR_DEV_SG LEDS_CLASS_FLASH LEDS_QCOM_FLASH; do
    if grep -Eq "^CONFIG_${config}=[ym]$" "$kernel_out/.config"; then
        echo "Refusing duplicate external driver for $config" >&2
        exit 5
    fi
done
build_external "$repo_root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/sg.c" sg "$kernel_src/drivers/scsi/scsi_logging.h"
build_qs_machine "$repo_root/tools/audio/qs/tb371fc_firstcard_listen.c" tb371fc_firstcard_listen
mkdir "$work_dir/flash"
cp "$kernel_src/drivers/leds/led-class-flash.c" "$kernel_src/drivers/leds/flash/leds-qcom-flash.c" "$work_dir/flash/"
printf '%s\n' 'obj-m := led-class-flash.o leds-qcom-flash.o' 'ccflags-y += -DCONFIG_LEDS_CLASS_FLASH_MODULE=1' > "$work_dir/flash/Makefile"
make -C "$kernel_src" O="$kernel_out" M="$work_dir/flash" ARCH="$ARCH" LLVM="$LLVM" LLVM_IAS="$LLVM_IAS" -j"$JOBS" modules
cp "$work_dir/flash/"*.ko "$output_dir/"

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
    prebuilt="${KM64_HMAC_INIT_PREBUILT:-${RESOURCE_ROOT:?set RESOURCE_ROOT}/reference/working-device/tb371fc_km64_hmac_init}"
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

# Preserve the verified module byte for byte, including its symbol versions.
cp "$qs" "$output_dir/snd-soc-tfa98xx.ko"
(cd "$output_dir" && sha256sum *.ko > MODULE-SHA256SUMS && sha256sum tb371fc_km64_hmac_init > USERSPACE-SHA256SUMS)
printf 'Built %s modules in %s\n' "$(find "$output_dir" -maxdepth 1 -name '*.ko' | wc -l | tr -d ' ')" "$output_dir"
