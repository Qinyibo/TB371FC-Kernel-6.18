#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
repo=$workspace/work/TB371FC-Kernel-Evolution-GPU
output=$workspace/outputs/tb371fc-m2-qca6390
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
run=$base/m2-qca6390
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
backup=${TB371FC_ROLLBACK:?set the WSL path to the verified OEM recovery backup}
name=${1:?specify a WLAN candidate suffix}
pack=$base/recovery-qca6390-$name-verified
export TB371FC_WLAN_RUNTIME=$base/wlan-$name.tar.gz
for file in build-tb371fc-linux618-diagnostic.sh pack-tb371fc-source-recovery.sh tb371fc-linux618-autoreturn.sh \
    tb371fc-linux618-pcie-probe.sh tb371fc-linux618-wlan-cdc.sh verify-tb371fc-linux618-source.py; do
    sed 's/\r$//' "$repo/scripts/$file" > "$base/project/scripts/$file"
    case "$file" in *.sh) bash -n "$base/project/scripts/$file" ;; esac
done
bash "$base/project/scripts/pack-tb371fc-source-recovery.sh" \
    "$run" "$carrier/r108-v37" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$mkbootimg" "$kexec" "$pack"
cp -- "$pack/tb371fc-source-recovery.img" "$output/tb371fc-m2-qca6390-$name.img"
cd "$output"
sha256sum -- tb371fc-m2-qca6390-*.img board.dtb pci-pwrctrl-pwrseq.ko > candidate.sha256
cat candidate.sha256
