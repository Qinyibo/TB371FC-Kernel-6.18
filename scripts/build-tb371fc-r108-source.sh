#!/usr/bin/env bash
set -euo pipefail

if (( $# != 3 )); then
    printf 'Usage: %s r108-source-dir original-kb50.config new-ext4-run-dir\n' "$0" >&2
    exit 2
fi

project=$(cd -- "$(dirname -- "$0")/.." && pwd)
reference=$(realpath -e -- "$1")
original_config=$(realpath -e -- "$2")
run=$(realpath -m -- "$3")
source=$run/source
out=$run/out
grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$run")")" = ext4
test "$(findmnt -n -o FSTYPE -T "$reference")" = ext4
printf '%s  %s\n' 4dcaebca4ccca59c5172b4e6c573bea22ed5b039a1cb8eab0fa45ff39bc6bf52 \
    "$original_config" | sha256sum -c -
test ! -e "$reference/include/config/auto.conf"
test ! -e "$reference/include/generated/autoconf.h"
test -f "$reference/drivers/staging/fw-api/fw/p226_compat.h"
export PATH=/usr/lib/llvm-21/bin:$PATH
clang-21 --version | sed -n '1p' | grep -E 'clang version 21\.1\.8([[:space:]]|$)'
command -v aarch64-linux-gnu-as
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=recovery-kexec KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP='Tue Nov 10 2026 21:00:00 +0800'

mkdir -- "$run"
mkdir -- "$source" "$out"
rsync -a --exclude=.git -- "$reference/" "$source/"
for patch in "$project/patches/recovery/0001-r108-arm64-separate-kexec-reset-helper.patch" \
             "$project"/patches/diagnostic/r108/*.patch; do
    sed 's/\r$//' "$patch" | patch --directory "$source" -p1 --batch --forward --fuzz=0
done
cp -- "$original_config" "$out/.config"
"$source/scripts/config" --file "$out/.config" --enable KEXEC --enable USB_CONFIGFS_ACM
args=(ARCH=arm64 CC=clang-21 CLANG_TRIPLE=aarch64-linux-gnu-
      CROSS_COMPILE=aarch64-linux-gnu- AS=aarch64-linux-gnu-as LOCALVERSION=-recovery-kexec)
flags="-Wno-error -Wno-error=strict-prototypes -Wno-error=implicit-int -Wno-error=incompatible-pointer-types -Wno-error=date-time -include $source/drivers/staging/fw-api/fw/p226_compat.h"
make -C "$source" O="$out" "${args[@]}" KCFLAGS="$flags" DYNAMIC_SINGLE_CHIP=qca6390 olddefconfig
for setting in KEXEC USB_CONFIGFS_ACM FW_LOADER_USER_HELPER; do
    grep -Fx "CONFIG_$setting=y" "$out/.config"
done
make -C "$source" O="$out" "${args[@]}" KCFLAGS="$flags" DYNAMIC_SINGLE_CHIP=qca6390 \
    -j"${JOBS:-$(nproc)}" Image
for symbol in machine_kexec __cpu_soft_restart arm64_relocate_new_kernel \
              __arm64_sys_kexec_load acm_alloc_instance fw_fallback_config; do
    grep -E "[[:space:]]$symbol$" "$out/System.map"
done
llvm-objdump -t "$out/vmlinux" | grep -w fw_fallback_config
sha256sum -- "$out/.config" "$out/arch/arm64/boot/Image" > "$run/build.sha256"
