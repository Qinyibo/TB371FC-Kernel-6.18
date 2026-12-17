set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
repo=$workspace/work/TB371FC-Kernel-Evolution-GPU
output=$workspace/outputs/tb371fc-m2-adreno
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
run=$base/m2-adreno
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
backup=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
name=${1:?specify a candidate suffix}
pack=$base/recovery-$name
firmware=$base/firmware-linux618
runtime=${2:--}
test "$(stat -c '%s' "$backup")" = 104857600
printf '%s  %s\n' 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$backup" |
    sha256sum -c -
for file in build-tb371fc-linux618-diagnostic.sh build-tb371fc-linux618-display-payload.sh \
    pack-tb371fc-source-recovery.sh tb371fc-linux618-autoreturn.sh \
    tb371fc-adreno-firmware-files.sh tb371fc-linux618-adreno-cdc.sh verify-tb371fc-linux618-source.py; do
    sed 's/\r$//' "$repo/scripts/$file" > "$base/project/scripts/$file"
    case "$file" in *.sh) bash -n "$base/project/scripts/$file" ;; esac
done
sed 's/\r$//' "$repo/configs/tb371fc-linux618-adreno.sha256" > "$base/project/configs/tb371fc-linux618-adreno.sha256"
sha256sum -c "$run/modules.sha256" > "$base/modules-check.log"
TB371FC_SOURCE_DISPLAY=tianma TB371FC_ADRENO_FIRMWARE=$firmware TB371FC_ADRENO_RUNTIME=$runtime \
    bash "$base/project/scripts/pack-tb371fc-source-recovery.sh" \
    "$run" "$carrier/r108-v37" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$mkbootimg" "$kexec" "$pack"
readback=$pack/readback/stage1/payload
(cd "$readback"; sha256sum -c SHA256SUMS)
mkdir -p "$output"
cp -- "$pack/tb371fc-source-recovery.img" "$output/tb371fc-m2-adreno-$name.img"
for file in "$readback/Image" "$readback/board.dtb" "$run/build.sha256" "$run/modules.sha256" \
    "$run/memory-audit.json" "$run/out/Module.symvers" "$run/out/include/config/kernel.release" \
    "$repo/configs/tb371fc-r5-adreno.sha256" "$repo/configs/tb371fc-linux618-adreno.sha256"; do
    if [[ -e "$output/${file##*/}" ]]; then
        cmp -- "$file" "$output/${file##*/}"
    else
        cp -- "$file" "$output/"
    fi
done
cp -- "$pack/payload/SHA256SUMS" "$output/stage2-$name.sha256"
cp -- "$run/out/drivers/video/backlight/tb371fc-ktz8866.ko" \
    "$run/out/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" "$output/"
cd "$output"
sha256sum -- tb371fc-m2-adreno-*.img Image board.dtb Module.symvers \
    tb371fc-ktz8866.ko panel-novatek-nt36523.ko > candidate.sha256
cat candidate.sha256
stat -c '%n %s bytes' "tb371fc-m2-adreno-$name.img"
