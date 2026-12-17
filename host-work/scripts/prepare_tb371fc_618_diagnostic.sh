#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
project=$here/TB371FC-Kernel-Evolution
ack=$here/TB371FC-Kernel-Evolution-ACK16
root=/var/tmp/tb371fc-evolution-6.18.64/diagnostic
reference=/var/tmp/tb371fc-evolution-6.18.64/native-display/source
source=$root/source
out=$root/out
pin=fd7cfd39c88596fec816639ad83cbf3e9d316372
mkdir -p "$root"
git -C "$reference" cat-file -e "$pin^{commit}"
git -C "$reference" worktree add --detach "$source" "$pin"
for patch in "$project"/patches/platform/*.patch; do
    git -C "$source" apply --whitespace=error-all "$patch"
done

apply_variant()
{
    local patch=$1 profile=$2 previous=$3
    local makefile=arch/arm64/boot/dts/qcom/Makefile
    git -C "$source" apply --whitespace=error-all --exclude="$makefile" "$patch"
    python3 - "$source/$makefile" "$profile" "$previous" <<'PY'
from pathlib import Path
import sys

path, profile, previous = sys.argv[1:]
path = Path(path)
contents = path.read_text()
prefix = 'dtb-$(CONFIG_ARCH_QCOM)\t+= sm8250-lenovo-tb371fc'
anchor = f'{prefix}{previous}.dtb\n'
assert contents.count(anchor) == 1, anchor
path.write_text(contents.replace(anchor, anchor + f'{prefix}{profile}.dtb\n'))
PY
}

git -C "$source" add -A
apply_variant "$ack/patches/android/0002-arm64-dts-qcom-add-tb371fc-usb2-variant.patch" -usb2 ''
git -C "$source" add -A
apply_variant "$ack/patches/android/0003-arm64-dts-qcom-enable-ufs-in-tb371fc-usb2-experiment.patch" -usb2-ufs -usb2
git -C "$source" add -A
git -C "$source" diff --cached --check

export ARCH=arm64 LLVM=-21
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$source" show -s --format=%cD "$pin")
export KBUILD_BUILD_TIMESTAMP
make -C "$source" O="$out" defconfig
"$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
    "$project/configs/tb371fc-linux618-diagnostic.config"
make -C "$source" O="$out" olddefconfig
for symbol in ARCH_QCOM BLK_DEV_INITRD RD_GZIP CONFIGFS_FS SERIAL_MSM SERIAL_MSM_CONSOLE \
              QCOM_COMMAND_DB QCOM_RPMH QCOM_RPMHPD REGULATOR_QCOM_RPMH SM_GCC_8250 \
              INTERCONNECT_QCOM_SM8250 QCOM_PDC ARM_SMMU PINCTRL_SM8250 \
              PHY_QCOM_USB_SNPS_FEMTO_V2 USB_DWC3 USB_DWC3_QCOM USB_DWC3_DUAL_ROLE \
              USB_GADGET USB_CONFIGFS USB_CONFIGFS_ACM SCSI_UFS_QCOM PHY_QCOM_QMP_UFS; do
    grep -Fx "CONFIG_$symbol=y" "$out/.config"
done
make -C "$source" O="$out" -j"$(nproc)" Image \
    qcom/sm8250-lenovo-tb371fc-usb2.dtb qcom/sm8250-lenovo-tb371fc-usb2-ufs.dtb
