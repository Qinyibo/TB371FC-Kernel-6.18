#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
repo=$workspace/work/TB371FC-continue
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
gpu=$base/m2-adreno
run=$base/m2-tianma-adreno-wlan-touch-r1
pack=$base/recovery-tianma-adreno-wlan-touch-r1
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
backup=${TB371FC_ROLLBACK:?set the WSL path to the verified OEM recovery backup}
qcom=arch/arm64/boot/dts/qcom
board=sm8250-lenovo-tb371fc-kexec-source
output=$workspace/outputs/tb371fc-m2-touch
mkdir -- "$run"
mkdir -p "$run/src/$qcom" "$run/out/$qcom" "$run/out/usr"
ln -s -- "$gpu/out/usr/gen_init_cpio" "$run/out/usr/gen_init_cpio"
ln -s -- "$gpu/out/arch/arm64/boot/Image" "$run/out/arch/arm64/boot/Image"
cp -- "$gpu/memory-audit.json" "$gpu/tb371fc-reboot" "$gpu/modules.sha256" "$run/"
src=$run/src/$qcom
cp -a -- "$gpu/source/$qcom/." "$src/"
sed 's/\r$//' "$repo"/patches/prototype/0003-*.patch |
    git -C "$run/src" apply --include="$qcom/sm8250-lenovo-tb371fc-qca6390.dtsi" --whitespace=error-all
sed 's/\r$//' "$repo"/patches/diagnostic/0007-*.patch |
    git -C "$run/src" apply --whitespace=error-all
sed 's/\r$//' "$repo"/patches/diagnostic/0008-*.patch |
    git -C "$run/src" apply --whitespace=error-all
prefix=$gpu/source/scripts/dtc/include-prefixes
target=$run/out/$qcom/$board.dtb
for suffix in main repeat; do
    /usr/lib/llvm-21/bin/clang -E -nostdinc -I "$prefix" -undef -D__DTS__ -x assembler-with-cpp \
        "$src/$board.dts" -o "$run/$suffix.preprocessed.dts"
    "$gpu/out/scripts/dtc/dtc" -o "$run/$suffix.dtb" -b 0 -i "$src" -i "$prefix" \
        -Wno-unique_unit_address -Wno-unit_address_vs_reg -Wno-avoid_unnecessary_addr_size \
        -Wno-alias_paths -Wno-graph_child_address -Wno-interrupt_map -Wno-simple_bus_reg \
        "$run/$suffix.preprocessed.dts"
done
cmp -- "$run/main.dtb" "$run/repeat.dtb"
cp -- "$run/main.dtb" "$target"
sha256sum -c "$gpu/build.sha256"
sha256sum -c "$gpu/modules.sha256" > "$run/modules-check.log"
sha256sum -- "$gpu/out/.config" "$run/out/arch/arm64/boot/Image" "$target" "$run/memory-audit.json" \
    "$run/tb371fc-reboot" "$gpu/out/Module.symvers" "$gpu/out/include/config/kernel.release" "$run/modules.sha256" \
    > "$run/build.sha256"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_SOURCE_DISPLAY=tianma
export TB371FC_ADRENO_FIRMWARE="$base/firmware-linux618"
export TB371FC_ADRENO_RUNTIME="$base/mesa/runtime.tar.gz"
export TB371FC_WLAN_RUNTIME="$base/wlan-oem-bdf.tar.gz"
export TB371FC_TIANMA_TOUCH_FIRMWARE="$repo/private-blobs/firmware/novatek_ts_tm_fw_6.bin"
test -s "$TB371FC_ADRENO_RUNTIME"
bash "$repo/scripts/pack-tb371fc-source-recovery.sh" \
    "$run" "$carrier/r108-v37" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$mkbootimg" "$kexec" "$pack"
mkdir -p "$output"
cp -- "$pack/tb371fc-source-recovery.img" "$output/tb371fc-m2-touch.img"
cp -- "$target" "$output/board.dtb"
cp -- "$run/modules.sha256" "$run/build.sha256" "$output/"
cp -- "$gpu/out/drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko" \
    "$gpu/out/drivers/input/touchscreen/nt36523/nt36523_ts.ko" "$gpu/out/drivers/video/backlight/tb371fc-ktz8866.ko" \
    "$gpu/out/drivers/gpu/drm/panel/panel-novatek-nt36523.ko" "$output/"
cd "$output"
sha256sum -- tb371fc-m2-touch.img board.dtb ./*.ko > candidate.sha256
cat candidate.sha256
