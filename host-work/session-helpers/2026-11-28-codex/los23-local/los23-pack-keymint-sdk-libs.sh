#!/usr/bin/env bash
set -euo pipefail

script=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/los23-pack-local.sh
root=/var/tmp/tb371fc-los23-local-20261128
previous=$root/local-test-017-l3
tag=local-test-020-keymint-libs
candidate=$root/$tag
export TB371FC_ANDROID_KERNEL=$root/kernel-boot-watchdog-l3/out
export TB371FC_ANDROID_TRANSPORT=$root/keymint-sdk-libs-transport
export TB371FC_ANDROID_WATCHDOG=kernel TB371FC_ANDROID_DEBUG=1 TB371FC_DIAG_CPUIDLE_OFF=1
export TB371FC_DIAG_CPUFREQ_REPORT=1 TB371FC_DIAG_NMI=0
unset TB371FC_DIAG_NMI_THRESHOLD TB371FC_DIAG_MAXCPUS

mkdir "$candidate"
cp -- "$previous/"{init,guard,receive-cdc,receive-sparse,fstab.first,watchdog-mode,cpufreq-report-mode} "$candidate/"
bash "$script" "$tag" pack
for file in Image board.dtb cmdline stage2-files; do
    cmp "$previous/readback/$file" "$candidate/readback/$file"
done
cmp <(grep -Ev '^vendor ' "$previous/image-list") <(grep -Ev '^vendor ' "$candidate/image-list")
if cmp -s "$previous/image-list" "$candidate/image-list"; then
    printf 'Expected a new vendor RAM payload\n' >&2
    exit 1
fi
gzip -dc "$candidate/readback/initramfs.cpio.gz" |
    cpio --quiet -i --to-stdout 'tb371fc-image-list' | cmp "$candidate/image-list" -
