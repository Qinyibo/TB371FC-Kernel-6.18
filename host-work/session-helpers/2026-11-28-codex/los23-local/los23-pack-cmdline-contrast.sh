#!/usr/bin/env bash
set -euo pipefail

script=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/los23-pack-local.sh
root=/var/tmp/tb371fc-los23-local-20261128
kernel=$root/kernel-boot-watchdog-l3/out
transport=$root/keymint-sdk-libs-transport
changed_image=
changed_member=
added_member=
export TB371FC_DIAG_CSD=0 TB371FC_DIAG_IPI_TRACE=0
unset TB371FC_DIAG_NMI_THRESHOLD TB371FC_DIAG_MAXCPUS TB371FC_WATCHDOG_OPEN_TIMEOUT
unset TB371FC_ANDROID_BOARD_DTB TB371FC_ANDROID_IMAGE_ORDER TB371FC_ANDROID_NCM_FIXTURE
case ${1:?supply a command-line, image, or USB contrast} in
    cpufreq-off)
        previous=$root/local-test-020-keymint-libs
        tag=local-test-021-cpufreq-off
        delta=cpufreq.off=1
        export TB371FC_DIAG_NOHZ_OFF=0
        ;;
    nohz-off)
        previous=$root/local-test-021-cpufreq-off
        tag=local-test-022-nohz-off
        delta=nohz=off
        export TB371FC_DIAG_NOHZ_OFF=1
        ;;
    csd-debug)
        previous=$root/local-test-022-nohz-off
        tag=local-test-023-csd-debug
        delta=csdlock_debug=1
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1
        ;;
    linux612)
        previous=$root/local-test-022-nohz-off
        tag=local-test-024-linux612
        delta=''
        kernel=$root/linux-612-reference/out
        export TB371FC_DIAG_NOHZ_OFF=1
        ;;
    ipi-trace)
        previous=$root/local-test-023-csd-debug
        tag=local-test-025-ipi-trace
        delta='trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K ftrace_dump_on_oops sysctl.kernel.panic_on_rcu_stall=1'
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        ;;
    wifi-apex-cache)
        previous=$root/local-test-025-ipi-trace
        tag=local-test-026-wifi-apex-cache
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/wifi-apex-cache-transport
        changed_image=data
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        ;;
    single-cpu)
        previous=$root/local-test-025-ipi-trace
        tag=local-test-027-single-cpu
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_DIAG_MAXCPUS=1
        ;;
    policy-cache)
        previous=$root/local-test-025-ipi-trace
        tag=local-test-028-policy-cache
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_image=vendor
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        ;;
    linux612-policy-cache)
        previous=$root/local-test-024-linux612
        tag=local-test-029-linux612-policy-cache
        delta=''
        kernel=$root/linux-612-reference/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_image=vendor
        export TB371FC_DIAG_NOHZ_OFF=1
        ;;
    ncm-detach)
        previous=$root/local-test-028-policy-cache
        tag=local-test-032-ncm-detach
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_member=init
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        ;;
    ncm-long-watchdog)
        previous=$root/local-test-032-ncm-detach
        tag=local-test-036-ncm-long-watchdog
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    ramoops)
        previous=$root/local-test-036-ncm-long-watchdog
        tag=local-test-042-ramoops-report
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_member=init
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    boot-hal-oneshot)
        previous=$root/local-test-042-ramoops-report
        tag=local-test-043-boot-hal-oneshot
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/boot-hal-oneshot-transport
        changed_image=vendor
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    wifi-apex-cache-precompiled|all-apex-cache)
        previous=$root/local-test-042-ramoops-report
        if [ "$1" = all-apex-cache ]; then
            tag=local-test-046-all-apex-cache
            transport=$root/all-apex-cache-transport
        else
            tag=local-test-044-wifi-apex-cache
            transport=$root/wifi-apex-cache-precompiled-transport
        fi
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        changed_image=data
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    all-apex-cache-data-first|ncm-observe)
        if [ "$1" = ncm-observe ]; then
            previous=$root/local-test-048-all-apex-cache-data-first
            tag=local-test-050-ncm-observe-r2
            changed_member='init bin/tb371fc-cdc-receive'
        else
            previous=$root/local-test-046-all-apex-cache
            tag=local-test-048-all-apex-cache-data-first
            changed_member=tb371fc-image-list
        fi
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/all-apex-cache-transport
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    ncm-chunks)
        previous=$root/local-test-050-ncm-observe-r2
        tag=local-test-053-ncm-chunks
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/all-apex-cache-chunk-transport
        changed_member=init
        added_member=tb371fc-ncm-chunks
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sdcc2-probe|sdcc2-android|sdcc2-export|sdcc2-export-resume)
        if [ "$1" = sdcc2-android ]; then
            previous=$root/local-test-046-all-apex-cache
            tag=local-test-054-sdcc2-android
            transport=$root/all-apex-cache-transport
            sd_init=los23-sdcc2-load-android.sh
        elif [[ "$1" == sdcc2-export* ]]; then
            previous=$root/local-test-042-ramoops-report
            if [ "$1" = sdcc2-export-resume ]; then
                tag=local-test-056-sdcc2-export-resume
            else
                tag=local-test-055-sdcc2-export
            fi
            transport=$root/keymint-with-precompiled-policy-transport
            sd_init=los23-sdcc2-export.sh
        else
            previous=$root/local-test-042-ramoops-report
            tag=local-test-052-sdcc2-readonly
            transport=$root/keymint-with-precompiled-policy-transport
            sd_init=los23-sdcc2-readonly-probe.sh
        fi
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        changed_member=init
        added_member=bin/sdhci-msm.ko
        if [[ "$1" == sdcc2-export* ]]; then
            added_member+=' tb371fc-sd-export-identity'
        fi
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-data-first)
        previous=$root/local-test-054-sdcc2-android
        tag=local-test-057-sd-data-first
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        delta=''
        changed_member='init tb371fc-image-list'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-hs-50mhz)
        previous=$root/local-test-057-sd-data-first
        tag=local-test-058-sd-hs-50mhz
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        delta=''
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-health)
        previous=$root/local-test-058-sd-hs-50mhz
        tag=local-test-059-sd-health
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        delta=''
        changed_member=init
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-host-verified)
        previous=$root/local-test-059-sd-health
        tag=local-test-060-sd-host-verified
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        delta=''
        changed_member=init
        added_member=tb371fc-sd-samples
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-volatile-misc)
        previous=$root/local-test-060-sd-host-verified
        tag=local-test-062-sd-volatile-misc
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        delta=''
        changed_member=init
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    android-configfs)
        previous=$root/local-test-062-sd-volatile-misc
        tag=local-test-063-android-configfs
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-android-configfs/out
        delta=''
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-native-display)
        previous=$root/local-test-063-android-configfs
        tag=local-test-064-sd-native-display
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-android-configfs/out
        delta=''
        changed_member=init
        added_member='bin/panel-novatek-nt36523.ko bin/tb371fc-ktz8866.ko'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-native-display-msmdrm)
        previous=$root/local-test-069-msmdrm
        tag=local-test-070-msmdrm-single-display
        transport=$root/all-apex-cache-transport
        kernel=$root/kernel-android-configfs/out
        delta=''
        changed_member=init
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-open-composer)
        previous=$root/local-test-064-sd-native-display
        tag=local-test-072-open-composer-vendor
        transport=$root/open-composer-transport
        delta=''
        changed_image=vendor
        changed_member='init tb371fc-image-list tb371fc-sd-samples'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-minigbm)
        previous=$root/local-test-073-system-dma-heap
        tag=local-test-074-minigbm
        transport=$root/minigbm-transport
        kernel=$root/kernel-system-dma-heap-r3/out
        delta=''
        changed_image=vendor
        changed_member='init tb371fc-image-list tb371fc-sd-samples'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-zygote-fd)
        previous=$root/local-test-074-minigbm
        tag=local-test-075-zygote-fd
        transport=$root/minigbm-transport
        kernel=$root/kernel-system-dma-heap-r3/out
        delta=''
        changed_member=bin/tb371fc-android-guard
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-memfd-ashmem)
        previous=$root/local-test-075-zygote-fd
        tag=local-test-076-memfd-ashmem
        transport=$root/minigbm-transport
        kernel=$root/kernel-memfd-ashmem-r1/out
        delta=''
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-graphics-vendor)
        previous=$root/local-test-076-memfd-ashmem
        tag=local-test-077-graphics-vendor
        transport=$root/graphics-v1-transport
        kernel=$root/kernel-memfd-ashmem-r1/out
        delta=''
        changed_image=vendor
        changed_member='init tb371fc-image-list tb371fc-sd-samples'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-memfd-nmi)
        previous=$root/local-test-076-memfd-ashmem
        tag=local-test-078-ashmem-nmi
        transport=$root/minigbm-transport
        kernel=$root/kernel-memfd-ashmem-nmi-r1/out
        delta='irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 watchdog_thresh=4'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    sd-system-dma-heap)
        previous=$root/local-test-072-open-composer-vendor
        tag=local-test-073-system-dma-heap
        transport=$root/open-composer-transport
        kernel=$root/kernel-system-dma-heap-r3/out
        delta=''
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    ncm-fixture)
        previous=$root/local-test-050-ncm-observe-r2
        tag=local-test-051-ncm-fixture-r2
        delta='tb371fc.ncm_fixture=1'
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/ncm-small-fixture-transport
        changed_image='data system'
        export TB371FC_ANDROID_NCM_FIXTURE=1
        export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    watchdog-trace|watchdog-pretimeout|watchdog-pretimeout-ioctl)
        if [ "$1" = watchdog-pretimeout-ioctl ]; then
            previous=$root/local-test-045-watchdog-trace
            tag=local-test-049-watchdog-pretimeout-ioctl-r2
            added_member=bin/tb371fc-set-watchdog-pretimeout
        elif [ "$1" = watchdog-pretimeout ]; then
            previous=$root/local-test-045-watchdog-trace
            tag=local-test-047-watchdog-pretimeout
        else
            previous=$root/local-test-042-ramoops-report
            tag=local-test-045-watchdog-trace
        fi
        delta=''
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_member=init
        export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    cdc-transfer)
        previous=$root/local-test-028-policy-cache
        tag=local-test-033-cdc-transfer
        kernel=$root/kernel-boot-watchdog-l3-csd/out
        transport=$root/keymint-with-precompiled-policy-transport
        changed_member=init
        export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
        export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
        ;;
    *) printf 'Unknown command-line contrast %s\n' "$1" >&2; exit 2 ;;
esac
candidate=$root/$tag
export TB371FC_ANDROID_KERNEL=$kernel
export TB371FC_ANDROID_TRANSPORT=$transport
export TB371FC_ANDROID_WATCHDOG=kernel TB371FC_ANDROID_DEBUG=1 TB371FC_DIAG_CPUIDLE_OFF=1
export TB371FC_DIAG_CPUFREQ_REPORT=1 TB371FC_DIAG_NMI=0 TB371FC_DIAG_CPUFREQ_OFF=1
if [ "$1" = sd-memfd-nmi ]; then
    export TB371FC_DIAG_NMI=1 TB371FC_DIAG_NMI_THRESHOLD=4
fi

mkdir "$candidate"
if [ "$1" = sd-memfd-nmi ]; then
    # The selected baseline init is reused, so pack-local skips init generation.
    printf '%s\n' "$TB371FC_DIAG_NMI" > "$candidate/nmi-mode"
fi
if [ "$1" = sd-open-composer ]; then
    kernel=$candidate/kernel-064
    mkdir -p "$kernel/arch/arm64/boot"
    ln -- "$previous/readback/Image" "$kernel/arch/arm64/boot/Image"
    cp -- "$TB371FC_SESSION_ROOT/outputs/tb371fc-linux618-android16/${previous##*/}/kernel.config" "$kernel/.config"
    cat > "$kernel/android-image.sha256" <<'HASHES'
975e7b4fbf392f23b4b9bbd028dd637cde925faffd9120d19bc95fcd3e0af074  .config
2d75c4898d76d996e9d0812cb87764f2e5f1c1d7d5625b660692c43eecc00e00  arch/arm64/boot/Image
HASHES
    export TB371FC_ANDROID_KERNEL=$kernel
fi
cp -- "$previous/"{init,guard,receive-cdc,receive-sparse,fstab.first,watchdog-mode,cpufreq-report-mode} "$candidate/"
if [ "$1" = ncm-chunks ]; then
    cp -- "$transport/chunks/chunks.sha256" "$candidate/ncm-chunks"
    python3 - "$candidate/init" "$(dirname "$script")/los23-ncm-receive-chunks.sh" <<'PY'
from pathlib import Path
import sys

init, receiver = map(Path, sys.argv[1:])
source = init.read_text()
start = source.index("while read -r name cloud_size digest; do\n")
end = source.index('        "$bb" gunzip -c |', start)
loop = """while read -r name cloud_size digest; do
    if ! (set -o pipefail; receive_chunks "$name" "$cloud_size" |
"""
init.write_text(source[:start] + receiver.read_text() + loop + source[end:])
PY
    bash -n "$candidate/init"
fi
if [[ "$1" == sdcc2-* ]]; then
    module=$kernel/drivers/mmc/host/sdhci-msm.ko
    test -s "$module"
    test -z "$(modinfo -F depends "$module")"
    test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = "$(cat "$kernel/include/config/kernel.release")"
    cp -- "$module" "$candidate/sdhci-msm.ko"
    if [[ "$1" == sdcc2-export* ]]; then
        [[ "${TB371FC_SD_EXPORT_SECTORS:?set the measured sector count}" =~ ^[0-9]+$ ]]
        [[ "${TB371FC_SD_EXPORT_SHA256:?set the measured card fingerprint}" =~ ^[0-9a-f]{64}$ ]]
        printf '%s %s\n' "$TB371FC_SD_EXPORT_SECTORS" "$TB371FC_SD_EXPORT_SHA256" > "$candidate/sd-export-identity"
    fi
    board_dtb=$candidate/sdcc2-board.dtb
    cp -- "$previous/readback/board.dtb" "$board_dtb"
    node=/soc@0/mmc@8804000
    test "$(fdtget "$board_dtb" "$node" status)" = disabled
    for prop in vmmc-supply vqmmc-supply cd-gpios redriver-power-gpios; do
        fdtget -tx "$board_dtb" "$node" "$prop"
    done
    fdtput -ts "$board_dtb" "$node" status okay
    fdtput -tu "$board_dtb" "$node" max-frequency 25000000
    fdtput "$board_dtb" "$node" no-1-8-v
    export TB371FC_ANDROID_BOARD_DTB=$board_dtb
    helper_dir=$(dirname "$script")
    python3 - "$candidate/init" "$helper_dir/los23-sdcc2-open.sh" "$helper_dir/$sd_init" "$1" <<'PY'
from pathlib import Path
import sys

init, sd_open, sd_run = map(Path, sys.argv[1:4])
source = init.read_text()
start = source.index("ncm_function=")
end = source.index('write_attribute "$gadget/UDC"', start)
source = source[:start] + source[end:]
start = source.index("read -r ncm_iface")
end = source.index("while :; do", start)
source = source[:start] + source[end:]
marker = '"$bb" mount -t tmpfs -o size=4600m'
board_input = source[:source.index(marker)] + sd_open.read_text() + sd_run.read_text()
if sys.argv[4] == "sdcc2-android":
    android = 'printf \'<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC'
    board_input += source[source.index(android):]
init.write_text(board_input)
PY
    bash -n "$candidate/init"
fi
if [ "$1" = ncm-observe ]; then
    helper_dir=$(dirname "$script")
    aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror -DTB371FC_NCM_TRACE \
        "$helper_dir/tb371fc-cdc-receive.c" -o "$candidate/receive-cdc"
    python3 - "$candidate/init" "$helper_dir/los23-ncm-observe.sh" <<'PY'
from pathlib import Path
import sys

init, snippet = map(Path, sys.argv[1:])
source = init.read_text()
start = "while read -r name cloud_size digest; do\n"
stop = "done < /tb371fc-image-list\n"
ok = next(line for line in source.splitlines(keepends=True) if "TB371FC_ANDROID_IMAGE_OK %s" in line)
if source.count(start) != 1 or source.count(stop) != 1 or source.count(ok) != 1:
    raise ValueError("Missing unique RAM receive loop")
source = source.replace(start, snippet.read_text() + start)
source = source.replace(ok, ok + '    transfer_checkpoint "verified-$name"\n')
source = source.replace(stop, stop + '''
kill "$transfer_observer"
wait "$transfer_observer" 2>/dev/null || :
if "$bb" grep -qw 'tb371fc.ncm_fixture=1' /proc/cmdline; then
    printf '<6>TB371FC_NATIVE_NCM_FIXTURE_OK all three images verified\n' > /dev/kmsg
    "$bb" sleep 2
    /bin/tb371fc-reboot
    stop 'NCM fixture returned from reboot helper'
fi
''')
init.write_text(source)
PY
    bash -n "$candidate/init"
fi
if [[ "$1" == watchdog-trace || "$1" == watchdog-pretimeout* ]]; then
    helper_dir=$(dirname "$script")
    if [ "$1" = watchdog-pretimeout-ioctl ]; then
        aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror \
            "$helper_dir/tb371fc-set-watchdog-pretimeout.c" -o "$candidate/set-watchdog-pretimeout"
    fi
    python3 - "$candidate/init" "$helper_dir/los23-$1.sh" "$1" <<'PY'
from pathlib import Path
import sys

init, snippet = map(Path, sys.argv[1:3])
source = init.read_text()
marker = ("TB371FC_NATIVE_NCM_OFF CDC ACM re-enumerated" if sys.argv[3] == "watchdog-trace"
          else "TB371FC_NATIVE_WATCHDOG_TRACE_UNAVAILABLE")
lines = source.splitlines(keepends=True)
matching = [i for i, line in enumerate(lines) if marker in line]
if len(matching) != 1:
    raise ValueError("Missing unique post-NCM trace insertion point")
index = matching[0] + 1
if sys.argv[3] != "watchdog-trace":
    if lines[index].strip() != "fi":
        raise ValueError("Unexpected existing watchdog trace block")
    index += 1
lines.insert(index, snippet.read_text())
init.write_text("".join(lines))
PY
    bash -n "$candidate/init"
fi
if [ "$1" = ramoops ]; then
    board_dtb=$candidate/ramoops-board.dtb
    cp -- "$previous/readback/board.dtb" "$board_dtb"
    fdtput -c "$board_dtb" /reserved-memory/ramoops@9e400000
    fdtput -t s "$board_dtb" /reserved-memory/ramoops@9e400000 compatible ramoops
    fdtput -t x "$board_dtb" /reserved-memory/ramoops@9e400000 reg 0 9e400000 0 100000
    fdtput -t x "$board_dtb" /reserved-memory/ramoops@9e400000 record-size 10000
    fdtput -t x "$board_dtb" /reserved-memory/ramoops@9e400000 console-size 80000
    test "$(fdtget -tx "$board_dtb" /reserved-memory/ramoops@9e400000 reg)" = '0 9e400000 0 100000'
    test "$(fdtget -tx "$board_dtb" /reserved-memory/ramoops@9e400000 record-size)" = 10000
    test "$(fdtget -tx "$board_dtb" /reserved-memory/ramoops@9e400000 console-size)" = 80000
    export TB371FC_ANDROID_BOARD_DTB=$board_dtb
    python3 - "$candidate/init" <<'PY'
from pathlib import Path
import sys

init = Path(sys.argv[1])
content = init.read_text()
sysfs = '"$bb" mount -t sysfs sysfs /sys || stop \'could not mount sysfs\'\n'
serial = '"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff || stop \'CDC raw mode failed\'\n'
if content.count(sysfs) != 1 or content.count(serial) != 1:
    raise ValueError("Unexpected initramfs pstore insertion points")
content = content.replace(sysfs, sysfs + '''
"$bb" mkdir -p /sys/fs/pstore
if "$bb" mount -t pstore pstore /sys/fs/pstore; then
    pstore_status=mounted
else
    pstore_status=unavailable
fi
''')
content = content.replace(serial, serial + '''
printf 'TB371FC_PSTORE_BEGIN status=%s\\n' "$pstore_status" > /dev/ttyGS0
printf 'TB371FC_PSTORE_DRIVER_LOG_BEGIN\\n' > /dev/ttyGS0
"$bb" dmesg | "$bb" grep -iE 'ramoops|pstore|persistent RAM' > /dev/ttyGS0 || :
printf 'TB371FC_PSTORE_DRIVER_LOG_END\\n' > /dev/ttyGS0
if [ "$pstore_status" = mounted ]; then
    for record in /sys/fs/pstore/*; do
        [ -f "$record" ] || continue
        printf 'TB371FC_PSTORE_RECORD=%s\\n' "${record##*/}" > /dev/ttyGS0
        "$bb" wc -c < "$record" | "$bb" tr -d '\\n' | "$bb" sed 's/^/TB371FC_PSTORE_BYTES=/' > /dev/ttyGS0
        printf '\\n' > /dev/ttyGS0
        "$bb" cat "$record" > /dev/ttyGS0
    done
fi
printf 'TB371FC_PSTORE_END\\n' > /dev/ttyGS0
''')
init.write_text(content)
PY
    bash -n "$candidate/init"
fi
if [ "$1" = ncm-detach ]; then
    python3 - "$candidate/init" "$(dirname "$script")/los23-ncm-detach.sh" <<'PY'
from pathlib import Path
import sys

init, extra = map(Path, sys.argv[1:])
content = init.read_text()
relay = "/bin/tb371fc-android-guard relay &\n"
after_checks = "tb371fc_cpufreq_probe after-transfer\n"
if any(content.count(marker) != 1 for marker in (relay, after_checks)):
    raise ValueError("Unexpected NCM initramfs layout")
content = content.replace(relay, relay + "relay_pid=$!\n")
init.write_text(content.replace(after_checks, after_checks + extra.read_text() + "\n"))
PY
    bash -n "$candidate/init"
elif [ "$1" = cdc-transfer ]; then
    python3 - "$candidate/init" <<'PY'
from pathlib import Path
import sys

init = Path(sys.argv[1])
content = init.read_text()
start = content.index("ncm_function=")
end = content.index('write_attribute "$gadget/UDC"', start)
content = content[:start] + content[end:]
start = content.index("read -r ncm_iface")
end = content.index("while :; do\n", start)
content = content[:start] + content[end:]
receive = '/bin/tb371fc-cdc-receive "$size" ncm'
if content.count(receive) != 1 or "ncm_iface" in content or "ncm_function" in content:
    raise ValueError("Unexpected NCM configuration in the CDC transfer candidate")
init.write_text(content.replace(receive, '/bin/tb371fc-cdc-receive "$size" < /dev/ttyGS0'))
PY
    bash -n "$candidate/init"
fi
if [ "$1" = sd-data-first ]; then
    cp -- "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    python3 - "$candidate/init" "$(dirname "$script")/los23-sdcc2-load-android.sh" "$(dirname "$script")/los23-sdcc2-data-observe.sh" <<'PY'
from pathlib import Path
import sys

init, loader, observer = map(Path, sys.argv[1:])
source = init.read_text()
start = source.index("# System and vendor stay on read-only SD.")
end = source.index("printf '<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC", start)
init.write_text(source[:start] + observer.read_text() + loader.read_text() + source[end:])
PY
    bash -n "$candidate/init"
fi
if [ "$1" = sd-health ]; then
    cp -- "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    python3 - "$candidate/init" "$(dirname "$script")/los23-sdcc2-health.sh" <<'PY'
from pathlib import Path
import sys

init, health = map(Path, sys.argv[1:])
source = init.read_text()
marker = '# System and vendor stay on read-only SD.'
if source.count(marker) != 1:
    raise ValueError('Missing unique SD loader')
head, loader = source.split(marker)
loader = marker + loader
changes = (
    ('while read -r name _ digest; do\n', '    sd_report_health "before-$name"\n'),
    ('    sd_report "verifying $name"\n', '    sd_report_health "hashing-$name"\n'),
    ('done < /tb371fc-image-list\n', 'sd_report_health all-images-verified\n'),
)
for anchor, extra in changes:
    if loader.count(anchor) != 1:
        raise ValueError(f'Missing unique checkpoint: {anchor!r}')
    loader = loader.replace(anchor, anchor + extra)
init.write_text(head + health.read_text() + loader)
PY
    bash -n "$candidate/init"
fi
if [ "$1" = sd-hs-50mhz ]; then
    cp -- "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    node=/soc@0/mmc@8804000
    board_dtb=$candidate/sdcc2-board.dtb
    cp -- "$previous/readback/board.dtb" "$board_dtb"
    test "$(fdtget -tu "$board_dtb" "$node" max-frequency)" = 25000000
    fdtget "$board_dtb" "$node" no-1-8-v
    fdtput -tu "$board_dtb" "$node" max-frequency 50000000
    export TB371FC_ANDROID_BOARD_DTB=$board_dtb
fi
if [ "$1" = sd-host-verified ]; then
    cp -- "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    python3 - "$candidate" "$(dirname "$script")/los23-sdcc2-sample-android.sh" \
        "$TB371FC_SESSION_ROOT/outputs/tb371fc-microsd-20261129/TB371FC-LOS23" "$previous/image-list" <<'PY'
from hashlib import file_digest, sha256
from pathlib import Path
import sys

candidate, verify, staged, image_list = map(Path, sys.argv[1:])
expected = {row.split()[0]: row.split()[2] for row in image_list.read_text().splitlines()}
block_size = 1 << 20
with (candidate / 'sd-samples').open('w') as manifest:
    for name in ('system', 'vendor'):
        image = staged / f'{name}.raw'
        size = image.stat().st_size
        if size < 3 * block_size:
            raise ValueError(f'{image} is too small for distinct samples')
        with image.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != expected[name]:
                raise ValueError(f'{image} disagrees with the recovery-pinned digest')
            for index in (0, size // block_size // 2, size // block_size - 1):
                stream.seek(index * block_size)
                sample = stream.read(block_size)
                if len(sample) != block_size:
                    raise ValueError(f'{image} sample {index} was short')
                manifest.write(f'{name} {size} {index} {sha256(sample).hexdigest()}\n')

init = candidate / 'init'
source = init.read_text()
start = '# System and vendor stay on read-only SD.'
anchor = '        system|vendor) image=$sd_payload/$name.raw ;;'
if source.count(start) != 1 or source.count(anchor) != 1:
    raise ValueError('Missing unique SD verification point')
source = source.replace(start, verify.read_text() + start)
source = source.replace(anchor, '''        system|vendor)
            sd_verify_host_sample "$sd_payload/$name.raw" "$name" ||
                abort_transfer "SD identity samples did not match $name"
            continue
            ;;''')
init.write_text(source)
PY
    bash -n "$candidate/init"
fi
if [ "$1" = sd-volatile-misc ]; then
    cp -- "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    cp -- "$previous/sd-samples" "$candidate/sd-samples"
    board_dtb=$candidate/sd-misc-board.dtb
    cp -- "$previous/readback/board.dtb" "$board_dtb"
    android_dt=/firmware/android
    fstab_dt=$android_dt/fstab
    if fdtget -l "$board_dtb" "$android_dt" >/dev/null 2>&1; then
        printf 'Unexpected existing Android firmware node\n' >&2
        exit 1
    fi
    fdtput -p -ts "$board_dtb" "$android_dt" compatible android,firmware
    fdtput -p -ts "$board_dtb" "$fstab_dt" compatible android,fstab
    # Android prefers the DT fstab in first stage. Carry both original mounts.
    # It skips raw emmc entries, while the bootloader-message library uses /misc.
    while read -r dev mountpoint type mount_flags manager_flags; do
        entry=$fstab_dt/${mountpoint#/}
        fdtput -p -ts "$board_dtb" "$entry" dev "$dev"
        fdtput -ts "$board_dtb" "$entry" type "$type"
        fdtput -ts "$board_dtb" "$entry" mnt_flags "$mount_flags"
        fdtput -ts "$board_dtb" "$entry" fsmgr_flags "$manager_flags"
    done < <(cat "$candidate/fstab.first"; printf '/dev/block/loop3 /misc emmc defaults defaults\n')
    export TB371FC_ANDROID_BOARD_DTB=$board_dtb
    python3 - "$candidate/init" "$(dirname "$script")/los23-sdcc2-volatile-misc.sh" <<'PY'
from pathlib import Path
import sys

init, misc = map(Path, sys.argv[1:])
source = init.read_text()
anchor = '"$bb" umount -l /tb371fc-images || abort_transfer'
if source.count(anchor) != 1:
    raise ValueError('Missing unique RAM image detach')
init.write_text(source.replace(anchor, misc.read_text() + anchor))
PY
    bash -n "$candidate/init"
fi
if [ "$1" = android-configfs ]; then
    (cd "$kernel"; sha256sum -c android-modules.sha256)
    cp -- "$previous/sd-samples" "$candidate/sd-samples"
    cp -- "$kernel/drivers/mmc/host/sdhci-msm.ko" "$candidate/sdhci-msm.ko"
    if ! cmp -s "$previous/sdhci-msm.ko" "$candidate/sdhci-msm.ko"; then
        changed_member=bin/sdhci-msm.ko
    fi
fi
if [ "$1" = sd-native-display ]; then
    cp -- "$previous/"{sd-samples,sdhci-msm.ko} "$candidate/"
    for path in drivers/video/backlight/tb371fc-ktz8866.ko drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
        module=$kernel/$path
        test "$(modinfo -F vermagic "$module" | cut -d ' ' -f1)" = "$(cat "$kernel/include/config/kernel.release")"
        cp -- "$module" "$candidate/"
    done
    python3 - "$candidate/init" "$(dirname "$script")/los23-sdcc2-native-display.sh" <<'PY'
from pathlib import Path
import sys

init, display = map(Path, sys.argv[1:])
source = init.read_text()
block = display.read_text()
anchor = "printf '<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC"
if source.count(anchor) != 1 or "# Graphics bring-up before Android" in source:
    raise ValueError("Expected one Android handoff without a graphics setup block")
init.write_text(source.replace(anchor, block + anchor))
PY
    bash -n "$candidate/init"
elif [ "$1" = sd-native-display-msmdrm ]; then
    cmp "$previous/readback/Image" "$kernel/arch/arm64/boot/Image"
    for path in drivers/mmc/host/sdhci-msm.ko drivers/video/backlight/tb371fc-ktz8866.ko drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
        cmp "$previous/${path##*/}" "$kernel/$path"
    done
    cp -- "$previous/"{sd-samples,sdhci-msm.ko,tb371fc-ktz8866.ko,panel-novatek-nt36523.ko} "$candidate/"
    python3 - "$candidate/init" "$(dirname "$script")/los23-sdcc2-native-display.sh" <<'PY'
from pathlib import Path
import sys

init, display = map(Path, sys.argv[1:])
source = init.read_text()
block = display.read_text()
if source.count(block) != 2 or source.count(block + block) != 1:
    raise ValueError("Expected two adjacent copies of the graphics setup block")
init.write_text(source.replace(block + block, block))
PY
    bash -n "$candidate/init"
    cmp "$candidate/init" "$root/local-test-064-sd-native-display/init"
elif [ "$1" = sd-open-composer ] || [ "$1" = sd-minigbm ] || [ "$1" = sd-graphics-vendor ]; then
    cp -- "$previous/"{sdhci-msm.ko,tb371fc-ktz8866.ko,panel-novatek-nt36523.ko} "$candidate/"
    python3 - "$previous/sd-samples" "$candidate/sd-samples" "$transport/vendor.raw" "$candidate/init" "$1" <<'PY'
from hashlib import file_digest, sha256
from pathlib import Path
import sys

old_samples, new_samples, image, init = map(Path, sys.argv[1:5])
variant = sys.argv[5]
expected = dict(line.split()[::-1] for line in (image.parent / "images.sha256").read_text().splitlines())
size = image.stat().st_size
block_size = 1 << 20
if size < 3 * block_size:
    raise ValueError("Vendor image is too small for distinct samples")
samples = [line for line in old_samples.read_text().splitlines() if line.startswith("system ")]
if len(samples) != 3:
    raise ValueError("Expected three pinned system samples")
with image.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != expected[image.name]:
        raise ValueError("Vendor image digest differs")
    for index in (0, size // block_size // 2, size // block_size - 1):
        stream.seek(index * block_size)
        data = stream.read(block_size)
        if len(data) != block_size:
            raise ValueError("Short vendor sample")
        samples.append(f"vendor {size} {index} {sha256(data).hexdigest()}")
new_samples.write_text("\n".join(samples) + "\n")

source = init.read_text()
existing_paths = {
    "sd-minigbm": ("vendor-072.raw", "vendor-074.raw"),
    "sd-graphics-vendor": ("vendor-074.raw", "vendor-graphics-v1.raw"),
}
if variant in existing_paths:
    old, new = ("$sd_payload/" + name for name in existing_paths[variant])
    if source.count(old) != 2:
        raise ValueError(f"Expected two verified occurrences of {old}")
    init.write_text(source.replace(old, new))
    sys.exit(0)
verify = '            sd_verify_host_sample "$sd_payload/$name.raw" "$name" ||'
loop = '"$sd_payload/vendor.raw"'
if source.count(verify) != 1 or source.count(loop) != 1:
    raise ValueError("Expected one vendor SD verification and loop setup")
source = source.replace(verify, '''            image=$sd_payload/$name.raw
            if [ "$name" = vendor ]; then image=$sd_payload/vendor-072.raw; fi
            sd_verify_host_sample "$image" "$name" ||''')
init.write_text(source.replace(loop, '"$sd_payload/vendor-072.raw"'))
PY
    bash -n "$candidate/init"
elif [ "$1" = sd-zygote-fd ]; then
    helpers=$(dirname -- "$script")
    native=$TB371FC_SESSION_ROOT/work/TB371FC-android-continue/scripts/los23/native
    cp -- "$previous/"{sd-samples,sdhci-msm.ko,tb371fc-ktz8866.ko,panel-novatek-nt36523.ko} "$candidate/"
    (
        cd -- "$candidate"
        sed 's/\r$//' "$native/guard.c" > guard.c
        sed 's/\r$//' "$native/test-009.patch" > test-009.patch
        # Verify the previous guard can be reproduced before introducing the change.
        awk '/^diff --git / { include = ($3 == "a/guard.c") } include' test-009.patch | patch --fuzz=0 -p1
        aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror guard.c -o guard.baseline
        cmp -- "$previous/guard" guard.baseline
        patch --fuzz=0 -p1 < "$helpers/los23-guard-drop-inherited-tty.patch"
        aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror guard.c -o guard
    )
elif [ "$1" = sd-system-dma-heap ] || [ "$1" = sd-memfd-ashmem ] || [ "$1" = sd-memfd-nmi ]; then
    (cd "$kernel"; sha256sum -c android-modules.sha256)
    cp -- "$previous/sd-samples" "$candidate/sd-samples"
    for path in drivers/mmc/host/sdhci-msm.ko drivers/video/backlight/tb371fc-ktz8866.ko drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
        name=${path##*/}
        cp -- "$kernel/$path" "$candidate/$name"
        if ! cmp -s "$previous/$name" "$candidate/$name"; then
            changed_member="${changed_member:+$changed_member }bin/$name"
        fi
    done
fi
bash "$script" "$tag" pack
if [ "$1" = ramoops ]; then
    base_dtb=$candidate/ramoops-base.dtb
    cp -- "$candidate/readback/board.dtb" "$base_dtb"
    fdtput -r "$base_dtb" /reserved-memory/ramoops@9e400000
    dtc -I dtb -O dts -s -o "$candidate/previous-board.dts" "$previous/readback/board.dtb" 2>/dev/null
    dtc -I dtb -O dts -s -o "$candidate/ramoops-base.dts" "$base_dtb" 2>/dev/null
    cmp "$candidate/previous-board.dts" "$candidate/ramoops-base.dts"
    python3 "$(dirname "$script")/los23-audit-reserved-memory.py" \
        "$TB371FC_SESSION_ROOT/work/TB371FC-continue/scripts/prepare-tb371fc-kexec-memory.py" \
        /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-ab-002/b/r108-runtime.dtb \
        /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-ab-002/b/r108-iomem.txt \
        "$candidate/readback/board.dtb" > "$candidate/ramoops-audit.txt"
    grep -Fxq 'Unprotected OEM reservation overlaps: none' "$candidate/ramoops-audit.txt"
    grep -Fxq 'Candidate banks outside OEM iomem usable union: none' "$candidate/ramoops-audit.txt"
    grep -Fq -- '--mem-min=0xa4000000 --mem-max=0xae1fffff' \
        "$TB371FC_SESSION_ROOT/work/TB371FC-continue/scripts/tb371fc-r108-source-handoff.sh"
    python3 - <<'PY'
region = (0x9e400000, 0x9e500000)
kexec = (0xa4000000, 0xae200000)
if region[0] >= region[1] or kexec[0] >= kexec[1] or max(region[0], kexec[0]) < min(region[1], kexec[1]):
    raise SystemExit("ramoops overlaps the R108 kexec load window")
PY
elif [[ "$1" == sdcc2-* ]]; then
    base_dtb=$candidate/sdcc2-base.dtb
    cp -- "$candidate/readback/board.dtb" "$base_dtb"
    test "$(fdtget "$base_dtb" "$node" status)" = okay
    test "$(fdtget -tu "$base_dtb" "$node" max-frequency)" = 25000000
    fdtget "$base_dtb" "$node" no-1-8-v
    fdtput -ts "$base_dtb" "$node" status disabled
    fdtput -d "$base_dtb" "$node" max-frequency
    fdtput -d "$base_dtb" "$node" no-1-8-v
    dtc -I dtb -O dts -s "$previous/readback/board.dtb" > "$candidate/previous-board.dts" 2>/dev/null
    dtc -I dtb -O dts -s "$base_dtb" > "$candidate/sdcc2-base.dts" 2>/dev/null
    cmp "$candidate/previous-board.dts" "$candidate/sdcc2-base.dts"
elif [ "$1" = sd-hs-50mhz ]; then
    restore_dtb=$candidate/sdcc2-base.dtb
    cp -- "$candidate/readback/board.dtb" "$restore_dtb"
    test "$(fdtget -tu "$restore_dtb" "$node" max-frequency)" = 50000000
    fdtget "$restore_dtb" "$node" no-1-8-v
    fdtput -tu "$restore_dtb" "$node" max-frequency 25000000
    cmp "$previous/readback/board.dtb" "$restore_dtb"
elif [ "$1" = sd-volatile-misc ]; then
    result=$candidate/readback/board.dtb
    test "$(fdtget "$result" "$android_dt" compatible)" = android,firmware
    test "$(fdtget "$result" "$fstab_dt" compatible)" = android,fstab
    test "$(fdtget -l "$result" "$fstab_dt" | LC_ALL=C sort | paste -sd ' ' -)" = 'misc system vendor'
    while read -r dev mountpoint type mount_flags manager_flags; do
        entry=$fstab_dt/${mountpoint#/}
        test "$(fdtget "$result" "$entry" dev)" = "$dev"
        test "$(fdtget "$result" "$entry" type)" = "$type"
        test "$(fdtget "$result" "$entry" mnt_flags)" = "$mount_flags"
        test "$(fdtget "$result" "$entry" fsmgr_flags)" = "$manager_flags"
    done < <(cat "$previous/fstab.first"; printf '/dev/block/loop3 /misc emmc defaults defaults\n')
    restore_dtb=$candidate/sd-misc-base.dtb
    cp -- "$result" "$restore_dtb"
    fdtput -r "$restore_dtb" "$android_dt"
    diff -u <(dtc -I dtb -O dts -s "$previous/readback/board.dtb" 2>/dev/null) \
        <(dtc -I dtb -O dts -s "$restore_dtb" 2>/dev/null)
else
    cmp "$previous/readback/board.dtb" "$candidate/readback/board.dtb"
fi
if [ -n "$changed_image" ]; then
    changed_member=${changed_member:-tb371fc-image-list}
    python3 - "$previous/image-list" "$candidate/image-list" "$changed_image" <<'PY'
from pathlib import Path
import sys

old, new = (dict((row.split(maxsplit=1) for row in Path(name).read_text().splitlines()))
            for name in sys.argv[1:3])
if list(old) != list(new) or {key for key in old if old[key] != new[key]} != set(sys.argv[3].split()):
    raise ValueError("Unexpected RAM image list changes")
PY
elif [ "$1" = all-apex-cache-data-first ] || [ "$1" = sd-data-first ]; then
    cmp <(LC_ALL=C sort "$previous/image-list") <(LC_ALL=C sort "$candidate/image-list")
    test "$(cut -d ' ' -f 1 "$candidate/image-list" | paste -sd ' ' -)" = 'data system vendor'
else
    cmp "$previous/image-list" "$candidate/image-list"
fi
if [ -n "$changed_member" ]; then
    python3 - "$TB371FC_SESSION_ROOT" "$previous" "$candidate" "$changed_member" "$added_member" <<'PY'
import gzip
from pathlib import Path
from runpy import run_path
import sys

workspace, before, after = map(Path, sys.argv[1:4])
expected = {name.encode() for name in sys.argv[4].split()}
additions = {name.encode() for name in sys.argv[5].split()}
entries = run_path(str(workspace / "work/TB371FC-continue/scripts/repack-tb371fc-kexec-ram.py"))["newc_entries"]

def members(run):
    data = gzip.decompress((run / "readback/initramfs.cpio.gz").read_bytes())
    return {entry: data[start:end] for entry, start, _, _, end in entries(data)}

old, new = members(before), members(after)
if (old.keys() - new.keys() or new.keys() - old.keys() != additions
        or {name for name in old if old[name] != new[name]} != expected):
    raise ValueError(f"Unexpected initramfs differences, expected {expected} and additions {additions}")
PY
else
    cmp "$previous/readback/initramfs.cpio.gz" "$candidate/readback/initramfs.cpio.gz"
fi
case $1 in
    csd-debug)
        diff -- "$root/kernel-boot-watchdog-l3-csd/config.diff" <(
            printf '%s\n' ' CSD_LOCK_WAIT_DEBUG n -> y' '+CSD_LOCK_WAIT_DEBUG_DEFAULT n'
        )
        ;;
    linux612)
        grep -Eq '^6[.]12[.]114([+-]|$)' "$kernel/include/config/kernel.release"
        if cmp -s "$previous/readback/Image" "$candidate/readback/Image"; then exit 1; fi
        ;;
    android-configfs|sd-system-dma-heap|sd-memfd-ashmem|sd-memfd-nmi)
        cmp "$kernel/arch/arm64/boot/Image" "$candidate/readback/Image"
        if cmp -s "$previous/readback/Image" "$candidate/readback/Image"; then exit 1; fi
        ;;
    *) cmp "$previous/readback/Image" "$candidate/readback/Image" ;;
esac
case $1 in
    single-cpu)
        cmp <(sed 's/ nohz=off / nohz=off maxcpus=1 /' "$previous/readback/cmdline") "$candidate/readback/cmdline"
        ;;
    cdc-transfer|ncm-long-watchdog|ramoops)
        cmp <(sed 's/ watchdog[.]open_timeout=480 / watchdog.open_timeout=1120 /' "$previous/readback/cmdline") "$candidate/readback/cmdline"
        ;;
    sd-memfd-nmi)
        cmp <(sed "s/ csdlock_debug=1 / $delta csdlock_debug=1 /" "$previous/readback/cmdline") "$candidate/readback/cmdline"
        ;;
    *) cmp <(sed "s/$/${delta:+ $delta}/" "$previous/readback/cmdline") "$candidate/readback/cmdline" ;;
esac
