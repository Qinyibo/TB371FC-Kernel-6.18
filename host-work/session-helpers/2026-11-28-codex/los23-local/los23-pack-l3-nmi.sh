#!/usr/bin/env bash
set -euo pipefail

script=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/los23-pack-local.sh
run=/var/tmp/tb371fc-los23-local-20261128
export TB371FC_ANDROID_KERNEL=$run/kernel-boot-watchdog-l3-nmi/out
export TB371FC_ANDROID_TRANSPORT=$run/permissive-adb-transport
export TB371FC_ANDROID_WATCHDOG=kernel TB371FC_ANDROID_DEBUG=1 TB371FC_DIAG_CPUIDLE_OFF=1
export TB371FC_DIAG_CPUFREQ_REPORT=1 TB371FC_DIAG_NMI=1 TB371FC_DIAG_NMI_THRESHOLD=4

test -s "$TB371FC_ANDROID_KERNEL/android-image.sha256"
for symbol in INTERCONNECT INTERCONNECT_QCOM INTERCONNECT_QCOM_OSM_L3; do
    grep -Fx "CONFIG_${symbol}=y" "$TB371FC_ANDROID_KERNEL/.config"
done
grep -F 'icc-osm-l3.ko' "$TB371FC_ANDROID_KERNEL/modules.builtin"
bash "$script" local-test-019-l3-nmi pack
previous=$run/local-test-017-l3
candidate=$run/local-test-019-l3-nmi
cmp "$previous/readback/board.dtb" "$candidate/readback/board.dtb"
cmp "$previous/image-list" "$candidate/image-list"
cmp <(sed 's/$/ irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 watchdog_thresh=4/' "$previous/readback/cmdline") "$candidate/readback/cmdline"
