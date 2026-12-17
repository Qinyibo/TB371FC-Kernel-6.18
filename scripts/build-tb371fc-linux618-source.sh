#!/usr/bin/env bash
set -euo pipefail

if (( $# != 4 )); then
    printf 'Usage: %s linux-reference {runtime.dtb iomem.txt|- -} new-ext4-run-dir\n' "$0" >&2
    exit 2
fi

project=$(cd -- "$(dirname -- "$0")/.." && pwd)
reference=$(realpath -e -- "$1")
runtime=$2
iomem=$3
run=$(realpath -m -- "$4")
source=$run/source
out=$run/out
pin=fd7cfd39c88596fec816639ad83cbf3e9d316372
grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$run")")" = ext4
test "$(findmnt -n -o FSTYPE -T "$reference")" = ext4
for script in "$project/scripts/"{build-tb371fc-linux618-source,build-tb371fc-r108-source,\
tb371fc-linux618-diagnostic-init,tb371fc-r108-source-handoff,pack-tb371fc-source-recovery,\
build-tb371fc-linux618-diagnostic,build-tb371fc-r108-recovery-load-check}.sh; do
    bash -n "$script"
done

export PATH=/usr/lib/llvm-21/bin:$PATH
clang --version | sed -n '1p' | grep -E 'clang version 21\.1\.8([[:space:]]|$)'
ld.lld --version | grep -E 'LLD 21\.1\.8([[:space:]]|$)'
export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
export KCONFIG_NOTIMESTAMP=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$reference" show -s --format=%cD "$pin")
export KBUILD_BUILD_TIMESTAMP
jobs=${JOBS:-$(nproc)}

mkdir -- "$run"
git -C "$reference" -c core.autocrlf=false -c core.symlinks=true \
    worktree add --detach "$source" "$pin"
mkdir -- "$out" "$run/applied-patches"
patches=("$project"/patches/platform/*.patch
         "$project"/patches/diagnostic/0001-*.patch
         "$project"/patches/diagnostic/0003-*.patch
         "$project"/patches/diagnostic/0004-*.patch)
fragment=(
    "$project/configs/tb371fc-linux618-diagnostic.config"
    "$project/configs/tb371fc-linux618-kexec-early.config"
)
memory_args=()
profile=${TB371FC_SOURCE_PROFILE:-full}
unattended=${TB371FC_UNATTENDED:-0}
archive_dir=$project/host-work/outputs-raw/tb371fc-linux618-v35-v37-20261127/v37
archive=$archive_dir/board-ufs-enabled.dtb
case "$profile" in
    a) memory_args+=(--single-bank --legacy-tlmm); unattended=1 ;;
    b) memory_args+=(--single-bank); unattended=1 ;;
    full) ;;
    *) printf 'Unknown source profile: %s\n' "$profile" >&2; exit 2 ;;
esac
if [[ $runtime = - && $iomem = - ]]; then
    if [[ $profile = full ]]; then
        printf 'The full-RAM build needs the measured R108 runtime FDT and iomem.\n' >&2
        exit 2
    fi
    runtime=$archive
    memory_args+=(--v37-audit "$archive_dir/audit.json")
else
    runtime=$(realpath -e -- "$runtime")
    iomem=$(realpath -e -- "$iomem")
    memory_args+=(--iomem "$iomem")
fi
m2=${TB371FC_SOURCE_M2:-0}
display=${TB371FC_SOURCE_DISPLAY:-none}
adreno=${TB371FC_SOURCE_ADRENO:-0}
wlan=${TB371FC_SOURCE_WLAN:-0}
touch=${TB371FC_SOURCE_TOUCH:-0}
case "$display" in
    none) ;;
    tianma)
        if [[ $m2 != 1 || $profile != full ]]; then
            printf 'The Tianma display profile requires a full M2 build.\n' >&2
            exit 2
        fi
        ;;
    *) printf 'Unknown display profile: %s\n' "$display" >&2; exit 2 ;;
esac
if [[ $m2 = 1 ]]; then
    if [[ $profile != full ]]; then
        printf 'Use the standalone A/B profiles for the first recovery tests.\n' >&2
        exit 2
    fi
    unattended=1
    patches=("$project"/patches/platform/*.patch
             "$project"/patches/display/*.patch
             "$project"/patches/touch/*.patch
             "$project"/patches/prototype/*.patch
             "$project"/patches/peripherals/*.patch
             "$project"/patches/diagnostic/0001-*.patch
             "$project"/patches/diagnostic/0003-*.patch
             "$project"/patches/diagnostic/0004-*.patch)
    fragment+=("$project/configs/tb371fc-native-display.config"
               "$project/configs/tb371fc-linux618-display-touch.config"
               "$project/configs/tb371fc-linux618-pcie-wlan.config"
               "$project/configs/tb371fc-linux618-m2-modules.config")
    cat > "$run/m2-diagnostic.config" <<'EOF'
CONFIG_LOCALVERSION="-tb371fc-diag-m2"
CONFIG_MODVERSIONS=y
CONFIG_PSTORE_RAM=y
# CONFIG_DRM_SIMPLEDRM is not set
EOF
    fragment+=("$run/m2-diagnostic.config")
fi
if [[ $display = tianma ]]; then
    patches+=("$project"/patches/diagnostic/0005-*.patch)
fi
case "$adreno:$display" in
    0:*) ;;
    1:tianma) patches+=("$project"/patches/diagnostic/0006-*.patch) ;;
    *) printf 'The Adreno candidate requires TB371FC_SOURCE_ADRENO=1 and Tianma.\n' >&2; exit 2 ;;
esac
case "$wlan:$m2" in
    0:*) ;;
    1:1) patches+=("$project"/patches/diagnostic/0007-*.patch) ;;
    *) printf 'The WLAN candidate requires a full M2 build.\n' >&2; exit 2 ;;
esac
case "$touch:$display" in
    0:*) ;;
    1:tianma) patches+=("$project"/patches/diagnostic/0008-*.patch) ;;
    *) printf 'The touch candidate requires the Tianma profile.\n' >&2; exit 2 ;;
esac
if [[ $unattended = 1 ]]; then
    fragment+=("$project/configs/tb371fc-linux618-unattended.config")
    memory_args+=(--unattended)
    if [[ ${TB371FC_PON_BOOTLOADER:-0} = 1 ]]; then
        memory_args+=(--pon-bootloader)
    fi
fi
if [[ ${TB371FC_ENTRY_MARKER:-0} = 1 ]]; then
    patches+=("$project"/patches/diagnostic/0002-*.patch)
    printf 'CONFIG_TB371FC_KEXEC_ENTRY_FB=y\n' > "$run/entry-marker.config"
    fragment+=("$run/entry-marker.config")
    memory_args+=(--require-splash)
fi
qcom=arch/arm64/boot/dts/qcom
for patch in "${patches[@]}"; do
    normalized=$run/applied-patches/${patch##*/}
    sed 's/\r$//' "$patch" > "$normalized"
    args=()
    if [[ $m2 = 1 ]]; then
        case "$patch" in
            */patches/diagnostic/0001-*)
                args+=(--include="$qcom/sm8250-lenovo-tb371fc-usb2-ufs.dts")
                ;;
            */patches/diagnostic/0004-*)
                args+=(--exclude="$qcom/Makefile")
                ;;
        esac
    fi
    git -C "$source" apply --index --whitespace=error-all "${args[@]}" "$normalized"
done
if [[ $m2 = 1 ]]; then
    cat >> "$source/$qcom/Makefile" <<'EOF'

dtb-$(CONFIG_ARCH_QCOM)	+= sm8250-lenovo-tb371fc-usb2-ufs.dtb
ifneq ($(wildcard $(src)/sm8250-lenovo-tb371fc-kexec-memory.dtsi),)
dtb-$(CONFIG_ARCH_QCOM)	+= sm8250-lenovo-tb371fc-kexec-source.dtb
endif
EOF
    git -C "$source" add -- "$qcom/Makefile"
fi
git -C "$source" diff --cached --check
sha256sum -- "${patches[@]}" "${fragment[@]}" > "$run/inputs.sha256"

make -C "$source" O="$out" defconfig
(cd "$out"; "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" "${fragment[@]}")
make -C "$source" O="$out" olddefconfig
for symbol in ARM64_4K_PAGES ARM64_VA_BITS_48 FB FB_SIMPLE FRAMEBUFFER_CONSOLE \
              SERIAL_QCOM_GENI SERIAL_QCOM_GENI_CONSOLE PSTORE PSTORE_RAM PSTORE_CONSOLE \
              QCOM_RPMH QCOM_RPMHPD REGULATOR_QCOM_RPMH INTERCONNECT_QCOM_SM8250 \
              SM_GCC_8250 QCOM_PDC ARM_SMMU PINCTRL_SM8250 BLK_DEV_INITRD RD_GZIP \
              USB_DWC3 USB_DWC3_QCOM USB_DWC3_DUAL_ROLE USB_CONFIGFS USB_CONFIGFS_ACM \
              SCSI_UFS_QCOM PHY_QCOM_QMP PHY_QCOM_QMP_UFS; do
    grep -Fx "CONFIG_$symbol=y" "$out/.config"
done
if grep -Eq '^CONFIG_(EFI|RANDOMIZE_BASE|ARM64_VA_BITS_52|PSTORE_BLK)=[ym]' "$out/.config"; then
    printf 'The resolved configuration enables an excluded option.\n' >&2
    exit 1
fi
if [[ $unattended = 1 ]]; then
    for symbol in MODULES USB_CONFIGFS_RNDIS POWER_RESET_QCOM_PON NVMEM_REBOOT_MODE \
                  SYSCON_REBOOT_MODE QCOM_WDT WATCHDOG_NOWAYOUT WATCHDOG_SYSFS SOFTLOCKUP_DETECTOR DETECT_HUNG_TASK; do
        grep -Fx "CONFIG_$symbol=y" "$out/.config"
    done
    clang --target=aarch64-linux-gnu -Os -fuse-ld=lld -fno-pie -no-pie \
        -nostdlib -static -fno-stack-protector -Wl,-e,_start \
        "$project/scripts/tb371fc-reboot.c" -o "$run/tb371fc-reboot"
    bash -n "$project/scripts/tb371fc-linux618-autoreturn.sh"
    bash -n "$project/scripts/tb371fc-linux618-modules.sh"
fi
if [[ ${TB371FC_ENTRY_MARKER:-0} = 1 ]]; then
    grep -Fx 'CONFIG_TB371FC_KEXEC_ENTRY_FB=y' "$out/.config"
fi

board_dir=$out/arch/arm64/boot/dts/qcom
targets=(Image qcom/sm8250-lenovo-tb371fc-usb2-ufs.dtb)
if [[ $m2 = 1 ]]; then
    grep -Fx 'CONFIG_MODVERSIONS=y' "$out/.config"
    for symbol in DRM_PANEL_NOVATEK_NT36523 BACKLIGHT_TB371FC_KTZ8866 TOUCHSCREEN_NT36523_SPI \
                  ATH11K_PCI FUEL_GAUGE_MM8013 TYPEC_MUX_PS5169; do
        grep -Fx "CONFIG_$symbol=m" "$out/.config"
    done
    targets+=(modules)
fi
if [[ $display = tianma ]]; then
    for symbol in DRM_MSM SM_DISPCC_8250; do
        grep -Fx "CONFIG_$symbol=y" "$out/.config"
    done
fi
make -C "$source" O="$out" -j"$jobs" "${targets[@]}"
fdtget=$(command -v fdtget)
fdtput=$(command -v fdtput)
python3 "$project/scripts/prepare-tb371fc-kexec-memory.py" \
    --diagnostic "$board_dir/sm8250-lenovo-tb371fc-usb2-ufs.dtb" \
    --runtime "$runtime" --fdtget "$fdtget" --fdtput "$fdtput" \
    --load-start 0xa4000000 --load-end 0xae200000 --output "$run/memory-reference.dtb" \
    --dtsi-output "$source/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-memory.dtsi" \
    "${memory_args[@]}" \
    > "$run/memory-audit.json"
make -C "$source" O="$out" -j"$jobs" qcom/sm8250-lenovo-tb371fc-kexec-source.dtb
board=$board_dir/sm8250-lenovo-tb371fc-kexec-source.dtb
dtc -I dtb -O dts -s -o "$run/board.dts" "$board"
printf '%s  %s\n' 01c29f5e78ecc4fa40941ae2853d22be03996b3facea0305ab8a94805e994fb8 "$archive" |
    sha256sum -c -
dtc -I dtb -O dts -s -o "$run/v37.dts" "$archive"
diff -u "$run/v37.dts" "$run/board.dts" > "$run/v37-board.diff" || test "$?" = 1
verify_args=(--display "$display")
if [[ $adreno = 1 ]]; then
    verify_args+=(--adreno)
fi
if [[ $wlan = 1 ]]; then
    verify_args+=(--wlan)
fi
if [[ $touch = 1 ]]; then
    verify_args+=(--touch)
fi
python3 "$project/scripts/verify-tb371fc-linux618-source.py" \
    "$out/arch/arm64/boot/Image" "$board" "$run/memory-audit.json" "${verify_args[@]}"

llvm-nm "$out/vmlinux" > "$run/vmlinux.nm"
for symbol in primary_entry dwc3_qcom_probe dwc3_probe acm_alloc_instance qcom_geni_serial_probe \
              simplefb_probe ramoops_probe ufs_qcom_probe ufs_qcom_init qmp_ufs_probe; do
    grep -E "[[:space:]]$symbol$" "$run/vmlinux.nm"
done
llvm-objdump -d --disassemble-symbols=ufs_qcom_init,ufs_qcom_device_reset \
    "$out/vmlinux" > "$run/ufs-reset.disasm"
python3 "$project/scripts/test-tb371fc-linux618-diagnostic-init.py" \
    "$project/scripts/tb371fc-linux618-diagnostic-init.sh"
sha256sum -- "$out/.config" "$out/arch/arm64/boot/Image" "$board" "$run/memory-audit.json" \
    > "$run/build.sha256.tmp"
if [[ $unattended = 1 ]]; then
    sha256sum -- "$run/tb371fc-reboot" >> "$run/build.sha256.tmp"
fi
if [[ $m2 = 1 ]]; then
    test -s "$out/modules.order"
    while IFS= read -r module; do
        file=$out/${module%.o}
        [[ $file = *.ko ]] || file+=.ko
        llvm-readelf --file-header "$file" | grep -E 'Machine:[[:space:]]+AArch64' >/dev/null
        sha256sum -- "$file"
    done < "$out/modules.order" > "$run/modules.sha256.tmp"
    mv -- "$run/modules.sha256.tmp" "$run/modules.sha256"
    sha256sum -- "$out/Module.symvers" "$out/include/config/kernel.release" "$run/modules.sha256" \
        >> "$run/build.sha256.tmp"
fi
mv -- "$run/build.sha256.tmp" "$run/build.sha256"
printf 'BUILD_ONLY: %s\n' "$run"
