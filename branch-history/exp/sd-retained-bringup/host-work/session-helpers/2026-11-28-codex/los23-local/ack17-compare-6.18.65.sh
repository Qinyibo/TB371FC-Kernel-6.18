#!/usr/bin/env bash
set -euo pipefail

root=/var/tmp/tb371fc-ack17-lts-c22205f
archive=$root/ack-lts-c22205f.full.tar.gz
source=$root/source-clean
out=$root/olddefconfig-082
before=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/.config
test -s "$archive"
test -s "$before"
mkdir -- "$source" "$out"
tar -xzf "$archive" -C "$source" --strip-components=1
make -s -C "$source" kernelversion | tee "$out/version.txt"
grep -Fxq 6.18.65 "$out/version.txt"
cp -- "$before" "$out/.config"
make -s -C "$source" O="$out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
python3 "$source/scripts/diffconfig" "$before" "$out/.config" > "$out/config.diff"
grep -E '^(CONFIG_(RUST|ASHMEM|SHMEM|MEMFD_ASHMEM_SHIM|ANDROID_BINDER_IPC|ANDROID_BINDER_IPC_RUST|ANDROID_BINDERFS|DMABUF_HEAPS(_SYSTEM)?|PSTORE(_RAM|_CONSOLE)?|WATCHDOG(_NOWAYOUT|_HANDLE_BOOT_ENABLED)?|SECURITY_SELINUX|LSM|USB_LIBCOMPOSITE|USB_CONFIGFS_F_FS|USB_F_FS|INTERCONNECT_QCOM_SM8250|MMC_SDHCI_MSM))=' "$out/.config" | tee "$out/key-config.txt"
sha256sum "$archive" "$before" "$out/.config" "$out/config.diff" > "$out/SHA256SUMS"
