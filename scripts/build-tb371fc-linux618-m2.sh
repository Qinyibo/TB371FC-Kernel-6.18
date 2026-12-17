#!/usr/bin/env bash
set -euo pipefail

if (( $# != 3 )); then
    printf 'Usage: %s linux-reference {linux|android16} new-ext4-run-dir\n' "$0" >&2
    exit 2
fi
project=$(cd -- "$(dirname -- "$0")/.." && pwd)
reference=$(realpath -e -- "$1")
mode=$2
run=$(realpath -m -- "$3")
source=$run/source
out=$run/out
pin=fd7cfd39c88596fec816639ad83cbf3e9d316372
case "$mode" in linux|android16) ;; *) exit 2 ;; esac
grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$run")")" = ext4
test "$(findmnt -n -o FSTYPE -T "$reference")" = ext4
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=
export PATH=/usr/lib/llvm-21/bin:$PATH
clang --version | sed -n '1p' | grep -E 'clang version 21\.1\.8([[:space:]]|$)'
ld.lld --version | grep -E 'LLD 21\.1\.8([[:space:]]|$)'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$reference" show -s --format=%cD "$pin")
export KBUILD_BUILD_TIMESTAMP

mkdir -- "$run"
git -C "$reference" -c core.autocrlf=false worktree add --detach "$source" "$pin"
mkdir -- "$out" "$run/applied-patches"
series=("$project"/patches/platform/*.patch
        "$project"/patches/display/*.patch
        "$project"/patches/touch/*.patch
        "$project"/patches/prototype/*.patch
        "$project"/patches/diagnostic/0003-*.patch
        "$project"/patches/peripherals/*.patch)
for patch in "${series[@]}"; do
    normalized=$run/applied-patches/${patch##*/}
    sed 's/\r$//' "$patch" > "$normalized"
    git -C "$source" apply --index --whitespace=error-all "$normalized"
done
git -C "$source" diff --cached --check
configs=("$project/configs/tb371fc-linux618-kexec-early.config"
         "$project/configs/tb371fc-native-display.config"
         "$project/configs/tb371fc-linux618-display-touch.config"
         "$project/configs/tb371fc-linux618-pcie-wlan.config"
         "$project/configs/tb371fc-linux618-m2-modules.config")
if [[ $mode = android16 ]]; then
    configs+=("$project/configs/tb371fc-linux618-android16-mainline.config")
fi
sha256sum -- "${series[@]}" "${configs[@]}" > "$run/inputs.sha256"
make -C "$source" O="$out" defconfig
(cd "$out"; "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" "${configs[@]}")
make -C "$source" O="$out" olddefconfig
for symbol in MODULES DRM_MSM SM_DISPCC_8250 PCIE_QCOM POWER_SEQUENCING_QCOM_WCN; do
    grep -Fx "CONFIG_$symbol=y" "$out/.config"
done
for symbol in DRM_PANEL_NOVATEK_NT36523 BACKLIGHT_TB371FC_KTZ8866 TOUCHSCREEN_NT36523_SPI ATH11K_PCI FUEL_GAUGE_MM8013 TYPEC_MUX_PS5169; do
    grep -Fx "CONFIG_$symbol=m" "$out/.config"
done
if [[ $mode = android16 ]]; then
    for symbol in ANDROID_BINDER_IPC ANDROID_BINDERFS PSI CGROUP_BPF BPF_SYSCALL BPF_JIT \
                  SECURITY_SELINUX EROFS_FS F2FS_FS FS_ENCRYPTION ZRAM DM_VERITY USERFAULTFD; do
        grep -Fx "CONFIG_$symbol=y" "$out/.config"
    done
fi

prefix=sm8250-lenovo-tb371fc
profiles=(usb2-display-tianma usb2-display-boe usb2-display-tianma-touch
          usb2-display-boe-touch usb2-display-tianma-adreno usb2-display-tianma-pcie
          usb2-keyboard usb2-sdcc2 usb2-display-tianma-pcie-bt usb2-fuel-gauge)
targets=()
for profile in "${profiles[@]}"; do
    targets+=("qcom/$prefix-$profile.dtb")
done
make -C "$source" O="$out" -j"${JOBS:-$(nproc)}" Image "${targets[@]}" modules
llvm-nm "$out/vmlinux" > "$run/vmlinux.nm"
for symbol in msm_drm_bind disp_cc_sm8250_probe; do
    grep -E "[[:space:]]$symbol$" "$run/vmlinux.nm"
done
artifacts=("$out/.config" "$out/arch/arm64/boot/Image" "$out/Module.symvers" "$out/modules.order")
for target in "${targets[@]}"; do
    board=$out/arch/arm64/boot/dts/$target
    dtc -I dtb -O dts -s -o "$run/${target##*/}.dts" "$board"
    artifacts+=("$board")
done
while IFS= read -r module; do
    file="$out/${module%.o}"
    [[ $file = *.ko ]] || file+=.ko
    test -r "$file"
    llvm-readelf --file-header "$file" | grep -Eq 'Machine:[[:space:]]+AArch64'
    artifacts+=("$file")
done < "$out/modules.order"
sha256sum -- "${artifacts[@]}" > "$run/build.sha256"
printf 'BUILD_ONLY: M2 %s source tree and artifacts in %s\n' "$mode" "$run"
