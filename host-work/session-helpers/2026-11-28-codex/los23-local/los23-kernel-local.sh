#!/usr/bin/env bash
set -euo pipefail
data_root=/var/tmp/tb371fc-adreno-20261128-ubuntu
work=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}/work
source_dir=$data_root/m2-adreno/source
archive=$work/TB371FC-android-continue
run=/var/tmp/tb371fc-los23-local-20261128
kernel_dir=$run/kernel
mkdir -p "$kernel_dir"
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
if [ ! -s "$kernel_dir/.config" ]; then
    install -m 0644 "$archive/configs/los23/kernel-023.config" "$kernel_dir/.config"
fi
make -C "$source_dir" O="$kernel_dir" olddefconfig
"$source_dir/scripts/diffconfig" "$archive/configs/los23/kernel-023.config" "$kernel_dir/.config" > "$run/config-vs-023.diff"
for symbol in ANDROID_BINDER_IPC ANDROID_BINDERFS USB_CONFIGFS_ACM USB_CONFIGFS_F_FS U_SERIAL_CONSOLE SECURITY_SELINUX BLK_DEV_LOOP BLK_DEV_DM DM_VERITY EROFS_FS QCOM_WDT SCSI_UFS_QCOM; do
    if ! grep -Fxq "CONFIG_${symbol}=y" "$kernel_dir/.config"; then
        printf 'Missing Android candidate prerequisite: %s\n' "$symbol" >&2
        exit 1
    fi
done
make -C "$source_dir" O="$kernel_dir" -j"$(nproc)" Image
sha256sum "$kernel_dir/.config" "$kernel_dir/arch/arm64/boot/Image" > "$run/kernel.sha256"
cat "$run/kernel.sha256"
