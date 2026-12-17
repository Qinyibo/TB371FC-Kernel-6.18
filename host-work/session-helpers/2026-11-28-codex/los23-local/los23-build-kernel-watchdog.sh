#!/usr/bin/env bash
set -euo pipefail

helper=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source=$(realpath "${1:?supply the effective Linux 6.18.64 source}")
baseline=$(realpath "${2:?supply the previous kernel build directory}")
run=${3:?supply a fresh ext4 build directory}
mkdir "$run"
run=$(realpath "$run")
mkdir "$run/source" "$run/out"
cp -al "$source/." "$run/source/"
if [ -f "$run/source/.git" ]; then unlink "$run/source/.git"; fi
driver=drivers/watchdog/qcom-wdt.c
patched=$(mktemp "$run/qcom-wdt.XXXXXXXX")
patch --batch --fuzz=0 -o "$patched" "$run/source/$driver" "$helper/qcom-wdt-arm-at-probe.patch"
mv -- "$patched" "$run/source/$driver"
install -m 0644 "$baseline/.config" "$run/out/.config"
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/
export PATH=/usr/lib/llvm-21/bin:$PATH
export LOCALVERSION=''
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC' KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build
mode=${4:-watchdog}
case $mode in
    watchdog) ;;
    nmi|l3-nmi)
        "$run/source/scripts/config" --file "$run/out/.config" \
            -e ARM64_PSEUDO_NMI -e HARDLOCKUP_DETECTOR
        if [ "$mode" = l3-nmi ]; then
            "$run/source/scripts/config" --file "$run/out/.config" -e INTERCONNECT_QCOM_OSM_L3
        fi
        ;;
    l3)
        "$run/source/scripts/config" --file "$run/out/.config" -e INTERCONNECT_QCOM_OSM_L3
        ;;
    *) printf 'Expected watchdog, nmi, l3, or l3-nmi\n' >&2; exit 2 ;;
esac
make -C "$run/source" O="$run/out" olddefconfig
"$run/source/scripts/diffconfig" "$baseline/.config" "$run/out/.config" > "$run/config.diff"
case $mode in
    nmi|l3-nmi)
        for symbol in ARM64_PSEUDO_NMI HARDLOCKUP_DETECTOR HARDLOCKUP_DETECTOR_PERF PERF_EVENTS ARM_PMU; do
            grep -Fx "CONFIG_${symbol}=y" "$run/out/.config"
        done
        if [ "$mode" = l3-nmi ]; then
            for symbol in INTERCONNECT INTERCONNECT_QCOM INTERCONNECT_QCOM_OSM_L3; do
                grep -Fx "CONFIG_${symbol}=y" "$run/out/.config"
            done
        fi
        cat "$run/config.diff"
        ;;
    l3)
        for symbol in INTERCONNECT INTERCONNECT_QCOM INTERCONNECT_QCOM_OSM_L3; do
            grep -Fx "CONFIG_${symbol}=y" "$run/out/.config"
        done
        diff -- "$run/config.diff" <(printf ' INTERCONNECT_QCOM_OSM_L3 m -> y\n')
        ;;
    watchdog) test ! -s "$run/config.diff" ;;
esac
make -C "$run/source" O="$run/out" -j"$(nproc)" Image
cd "$run/out"
nm vmlinux | grep '__param_arm_at_probe' > "$run/watchdog-symbol.txt"
sha256sum .config arch/arm64/boot/Image > android-image.sha256
cat "$run/watchdog-symbol.txt" android-image.sha256
