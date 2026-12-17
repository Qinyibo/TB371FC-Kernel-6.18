#!/usr/bin/env bash
set -euo pipefail

workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
repo=$workspace/work/TB371FC-Kernel-Evolution
output=$workspace/outputs/tb371fc-m2-tianma
base=/var/tmp/tb371fc-tianma-20261128-codex
run=$base/m2-tianma-r2
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
backup=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
pack=$base/recovery-${1:-r2}

for script in build-tb371fc-linux618-diagnostic.sh build-tb371fc-linux618-display-payload.sh \
    build-tb371fc-r108-recovery-load-check.sh pack-tb371fc-source-recovery.sh \
    tb371fc-linux618-autoreturn.sh tb371fc-linux618-display-cdc.sh \
    tb371fc-linux618-display-smoke.sh verify-tb371fc-linux618-source.py write-tb371fc-colorbars.py; do
    cp -- "$repo/scripts/$script" "$base/project/scripts/"
    case "$script" in *.sh) bash -n "$base/project/scripts/$script" ;; esac
done
sha256sum -c "$run/build.sha256"
sha256sum -c "$run/modules.sha256" > "$base/modules-check.log"

TB371FC_SOURCE_DISPLAY=tianma bash "$base/project/scripts/pack-tb371fc-source-recovery.sh" \
    "$run" "$carrier/r108-v37" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$mkbootimg" "$kexec" "$pack"

readback=$pack/readback/stage1/payload
python3 "$base/project/scripts/verify-tb371fc-linux618-source.py" \
    "$readback/Image" "$readback/board.dtb" "$run/memory-audit.json" --display tianma
(cd "$readback"; sha256sum -c SHA256SUMS)
test "$(<"$run/out/include/config/kernel.release")" = '6.18.64-tb371fc-diag-m2-dirty'

mkdir -p "$output"
cp -- "$pack/tb371fc-source-recovery.img" "$output/tb371fc-m2-tianma-${1:-r2}.img"
for file in "$readback/Image" "$readback/board.dtb" "$run/build.sha256" "$run/modules.sha256" \
    "$run/memory-audit.json" "$run/out/Module.symvers" "$run/out/include/config/kernel.release"; do
    if [[ -e "$output/${file##*/}" ]]; then
        cmp "$file" "$output/${file##*/}"
    else
        cp -- "$file" "$output/"
    fi
done
cp -- "$pack/payload/SHA256SUMS" "$output/stage2-payload-${1:-r2}.sha256"
cp -- "$run/out/drivers/video/backlight/tb371fc-ktz8866.ko" \
    "$run/out/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" "$output/"
(cd "$output"; sha256sum tb371fc-m2-tianma-*.img Image board.dtb Module.symvers \
    tb371fc-ktz8866.ko panel-novatek-nt36523.ko > candidate.sha256; cat candidate.sha256)
stat -c '%n %s bytes' "$output/tb371fc-m2-tianma-${1:-r2}.img"
