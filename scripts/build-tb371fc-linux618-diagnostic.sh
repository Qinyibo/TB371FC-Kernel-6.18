#!/usr/bin/env bash
set -euo pipefail

reboot_helper=
if [[ ${1:-} = --unattended ]]; then
    reboot_helper=$(realpath -e -- "$2")
    shift 2
fi
tianma_display=0
if [[ ${1:-} = --tianma-display ]]; then
    test -n "$reboot_helper"
    tianma_display=1
    shift
fi
adreno_firmware=
adreno_runtime=
if [[ ${1:-} = --adreno ]]; then
    test -n "$reboot_helper"
    (( tianma_display ))
    adreno_firmware=$(realpath -e -- "$2")
    if [[ $3 != - ]]; then
        adreno_runtime=$(realpath -e -- "$3")
    fi
    shift 3
fi
wlan=0
wlan_runtime=
if [[ ${1:-} = --wlan ]]; then
    test -n "$reboot_helper"
    wlan=1
    shift
    if [[ ${1:-} = --wlan-runtime ]]; then
        wlan_runtime=$(realpath -e -- "$2")
        shift 2
    fi
fi
touch_firmware=
if [[ ${1:-} = --tianma-touch ]]; then
    (( tianma_display ))
    touch_firmware=$(realpath -e -- "$2")
    expected=9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574
    printf '%s  %s\n' "$expected" "$touch_firmware" | sha256sum -c -
    shift 2
fi
if (( $# != 6 )); then
    printf 'Usage: %s [--unattended reboot-helper [--tianma-display [--adreno firmware-dir runtime.tar.gz|-]] [--wlan [--wlan-runtime runtime.tar.gz]] [--tianma-touch firmware]] Image board.dtb busybox gen_init_cpio mkbootimg-checkout output.img\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
kernel=$(realpath -e -- "$1")
dtb=$(realpath -e -- "$2")
busybox=$(realpath -e -- "$3")
gen_init_cpio=$(realpath -e -- "$4")
mkbootimg=$(realpath -e -- "$5")
output=$(realpath -m -- "$6")

if [[ -e "$output" ]]; then
    printf 'Output already exists: %s\n' "$output" >&2
    exit 1
fi

if [[ $(od -An -tx1 -j56 -N4 "$kernel" | tr -d ' \n') != 41524d64 ||
      $(od -An -tx1 -N4 "$dtb" | tr -d ' \n') != d00dfeed ]]; then
    printf 'Use an uncompressed ARM64 Image and a standalone board DTB.\n' >&2
    exit 1
fi

printf '%s  %s\n' \
    52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933 \
    "$busybox" | sha256sum -c -
test "$(git -C "$mkbootimg" rev-parse HEAD)" = 167f905b0c2bf311fedb039e8b30840176750ae8
git -C "$mkbootimg" diff --exit-code HEAD -- mkbootimg.py

stage=$(mktemp -d)
trap 'rm -f -- "$stage"/{busybox,init,files,ramdisk.cpio.gz,boot.img,autoreturn,reboot-helper,module-server,display-cdc,display-smoke,pattern,adreno-cdc,pcie-probe,runtime.tar.gz,wlan.tar.gz,wlan-cdc,touch-cdc,touch.bin,a650_gmu.bin,a650_sqe.fw,a650_zap.mdt,a650_zap.b00,a650_zap.b01,a650_zap.b02}; rmdir -- "$stage"' EXIT
cd "$stage"
cp -- "$busybox" busybox
cp -- "$script_dir/tb371fc-linux618-diagnostic-init.sh" init
cat > files <<'EOF'
dir /bin 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /dev 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
file /init init 0755 0 0
file /bin/busybox busybox 0755 0 0
EOF
if [[ -n $reboot_helper ]]; then
    cp -- "$script_dir/tb371fc-linux618-autoreturn.sh" autoreturn
    cp -- "$reboot_helper" reboot-helper
    cp -- "$script_dir/tb371fc-linux618-modules.sh" module-server
    cat >> files <<'EOF'
file /bin/tb371fc-autoreturn autoreturn 0644 0 0
file /bin/tb371fc-reboot reboot-helper 0755 0 0
file /bin/tb371fc-modules module-server 0644 0 0
EOF
fi
if (( tianma_display )) || [[ -n $wlan_runtime ]]; then
    printf 'dir /test 0755 0 0\n' >> files
fi
if (( tianma_display )); then
    cp -- "$script_dir/tb371fc-linux618-display-cdc.sh" display-cdc
    cp -- "$script_dir/tb371fc-linux618-display-smoke.sh" display-smoke
    python3 "$script_dir/write-tb371fc-colorbars.py" > pattern
    cat >> files <<'EOF'
file /bin/tb371fc-display-cdc display-cdc 0644 0 0
file /bin/display-smoke display-smoke 0755 0 0
file /test/colorbars.xrgb8888 pattern 0444 0 0
EOF
fi
if [[ -n $adreno_firmware ]]; then
    source "$script_dir/tb371fc-adreno-firmware-files.sh"
    stage_adreno_firmware "$adreno_firmware" "$script_dir/../configs/tb371fc-linux618-adreno.sha256"
    cp -- "$script_dir/tb371fc-linux618-adreno-cdc.sh" adreno-cdc
    printf 'file /bin/tb371fc-adreno-cdc adreno-cdc 0755 0 0\n' >> files
    if [[ -n $adreno_runtime ]]; then
        gzip -t "$adreno_runtime"
        cp -- "$adreno_runtime" runtime.tar.gz
        printf 'file /test/adreno-runtime.tar.gz runtime.tar.gz 0444 0 0\n' >> files
    fi
fi
if (( wlan )); then
    cp -- "$script_dir/tb371fc-linux618-pcie-probe.sh" pcie-probe
    printf 'file /bin/tb371fc-pcie-probe pcie-probe 0755 0 0\n' >> files
fi
if [[ -n $wlan_runtime ]]; then
    gzip -t "$wlan_runtime"
    cp -- "$wlan_runtime" wlan.tar.gz
    cp -- "$script_dir/tb371fc-linux618-wlan-cdc.sh" wlan-cdc
    cat >> files <<'EOF'
file /test/wlan.tar.gz wlan.tar.gz 0444 0 0
file /bin/tb371fc-wlan-cdc wlan-cdc 0755 0 0
EOF
fi
if [[ -n $touch_firmware ]]; then
    cp -- "$touch_firmware" touch.bin
    cp -- "$script_dir/tb371fc-linux618-touch-cdc.sh" touch-cdc
    if [[ -z $adreno_firmware ]]; then
        printf 'dir /lib 0755 0 0\ndir /lib/firmware 0755 0 0\n' >> files
    fi
    printf 'file /lib/firmware/novatek_ts_tm_fw_6.bin touch.bin 0444 0 0\n' >> files
    printf 'file /bin/tb371fc-touch-cdc touch-cdc 0755 0 0\n' >> files
fi
"$gen_init_cpio" -t 0 files | gzip -n -9 > ramdisk.cpio.gz

# Use the load-address fields and page size from the archived TB371FC v2 header.
python3 -B "$mkbootimg/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
    --second_offset 0 --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 11.0.0 --os_patch_level 2024-02 \
    --cmdline 'console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect efi=noruntime' \
    --kernel "$kernel" --ramdisk ramdisk.cpio.gz --dtb "$dtb" --output boot.img
python3 -B "$script_dir/inspect-boot-v2.py" boot.img
(set -o noclobber; cat boot.img > "$output")
sha256sum -- "$output"
