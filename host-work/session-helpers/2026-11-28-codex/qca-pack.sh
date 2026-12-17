set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
repo=$workspace/work/TB371FC-Kernel-Evolution-GPU
output=$workspace/outputs/tb371fc-m2-qca6390
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
gpu=$base/m2-adreno
run=$base/m2-qca6390
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
backup=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
qcom=arch/arm64/boot/dts/qcom
board=sm8250-lenovo-tb371fc-kexec-source
power=drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko
pack=$base/recovery-qca6390
mkdir -- "$run"
mkdir -p "$run/src/$qcom" "$run/out/$qcom" "$run/out/usr"
ln -s -- "$gpu/out/usr/gen_init_cpio" "$run/out/usr/gen_init_cpio"
ln -s -- "$gpu/out/arch/arm64/boot/Image" "$run/out/arch/arm64/boot/Image"
cp -- "$gpu/memory-audit.json" "$gpu/tb371fc-reboot" "$gpu/modules.sha256" "$run/"

src=$run/src/$qcom
cp -a -- "$gpu/source/$qcom/." "$src/"
for n in 0006 0005; do
    patch=("$repo"/patches/diagnostic/"$n"-*.patch)
    sed 's/\r$//' "$patch" | git -C "$run/src" apply -R --whitespace=error-all
done
# Install only the shared wiring description from the archived platform variant.
sed 's/\r$//' "$repo"/patches/prototype/0003-*.patch |
    git -C "$run/src" apply --include="$qcom/sm8250-lenovo-tb371fc-qca6390.dtsi" --whitespace=error-all
sed 's/\r$//' "$repo"/patches/diagnostic/0007-*.patch | git -C "$run/src" apply --whitespace=error-all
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

for file in build-tb371fc-linux618-diagnostic.sh pack-tb371fc-source-recovery.sh tb371fc-linux618-autoreturn.sh \
    tb371fc-linux618-pcie-probe.sh verify-tb371fc-linux618-source.py; do
    sed 's/\r$//' "$repo/scripts/$file" > "$base/project/scripts/$file"
    case "$file" in *.sh) bash -n "$base/project/scripts/$file" ;; esac
done
bash "$base/project/scripts/pack-tb371fc-source-recovery.sh" \
    "$run" "$carrier/r108-v37" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$mkbootimg" "$kexec" "$pack"
mkdir -p "$output"
cp -- "$pack/tb371fc-source-recovery.img" "$output/tb371fc-m2-qca6390-pcie.img"
cp -- "$target" "$output/board.dtb"
cp -- "$gpu/out/$power" "$run/modules.sha256" "$run/build.sha256" "$output/"
(cd "$output"; sha256sum tb371fc-m2-qca6390-pcie.img board.dtb pci-pwrctrl-pwrseq.ko > candidate.sha256; cat candidate.sha256)
