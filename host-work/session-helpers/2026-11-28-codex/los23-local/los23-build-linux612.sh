#!/usr/bin/env bash
set -euo pipefail

source=$(realpath "${1:?supply verified Linux 6.12.114 source}")
baseline=$(realpath "${2:?supply the test-022 config}")
watchdog_patch=$(realpath "${3:?supply the existing watchdog diagnostic patch}")
out=${4:?supply a new ext4 output directory}
jobs=${5:-$(nproc)}
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build

test "$(make --no-print-directory -s -C "$source" kernelversion)" = 6.12.114
patch --dry-run --fuzz=0 -d "$source" -p1 < "$watchdog_patch"
mkdir "$out"
out=$(realpath "$out")
patch --fuzz=0 -d "$source" -p1 < "$watchdog_patch"
cp -- "$baseline" "$out/.config"
make -C "$source" O="$out" olddefconfig
"$source/scripts/diffconfig" "$baseline" "$out/.config" > "$out/config.diff"
for symbol in QCOM_WDT WATCHDOG_HANDLE_BOOT_ENABLED INTERCONNECT_QCOM_SM8250 INTERCONNECT_QCOM_OSM_L3 \
    USB_DWC3 USB_DWC3_QCOM USB_CONFIGFS_ACM USB_CONFIGFS_NCM U_SERIAL_CONSOLE \
    SCSI_UFSHCD SCSI_UFS_QCOM BLK_DEV_LOOP TMPFS EROFS_FS F2FS_FS DM_VERITY \
    ANDROID_BINDER_IPC ANDROID_BINDERFS SECURITY_SELINUX; do
    grep -Fx "CONFIG_${symbol}=y" "$out/.config"
done
make -C "$source" O="$out" -j"$jobs" Image
cd "$out"
llvm-nm vmlinux | grep -E ' __param_arm_at_probe$'
sha256sum .config arch/arm64/boot/Image > android-image.sha256
cat android-image.sha256
