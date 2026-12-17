#!/usr/bin/env bash
set -euo pipefail

if (( $# < 5 || $# > 6 )); then
    printf 'Usage: %s Image board.dtb busybox gen_init_cpio output-directory [firmware-or-PCIe-module]\n' "$0" >&2
    exit 2
fi

here=$(cd -- "$(dirname -- "$0")" && pwd)
image=$(realpath -e -- "$1")
dtb=$(realpath -e -- "$2")
busybox=$(realpath -e -- "$3")
gen_cpio=$(realpath -e -- "$4")
output=$(realpath -m -- "$5")
firmware=${6:-}
gpu=false
probe=

[[ ! -e "$output" && ! -L "$output" ]] || { printf 'Output exists: %s\n' "$output" >&2; exit 1; }
[[ $(od -An -tx1 -j56 -N4 "$image" | tr -d ' \n') == 41524d64 ]]
[[ $(od -An -tx1 -N4 "$dtb" | tr -d ' \n') == d00dfeed ]]
printf '%s  %s\n' 52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933 \
    "$busybox" | sha256sum -c -

case ${dtb##*/} in
    sm8250-lenovo-tb371fc-usb2-display-tianma-touch.dtb)
        fw_name=novatek_ts_tm_fw_6.bin
        fw_sha=9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574 ;;
    sm8250-lenovo-tb371fc-usb2-display-boe-touch.dtb)
        fw_name=novatek_ts_fw_boe_6.bin
        fw_sha=6611efef1126dad4ef588311a7bbbf54503d03afdf7d972d4bf14c44567bf3c4 ;;
    sm8250-lenovo-tb371fc-usb2-display-boe.dtb|sm8250-lenovo-tb371fc-usb2-display-tianma.dtb)
        fw_name= ;;
    sm8250-lenovo-tb371fc-usb2-display-tianma-adreno.dtb)
        fw_name=
        probe=adreno
        gpu=true ;;
    sm8250-lenovo-tb371fc-usb2-display-tianma-pcie.dtb)
        fw_name=
        probe=pcie ;;
    *) printf 'Use one of the TB371FC USB2 display DTBs.\n' >&2; exit 2 ;;
esac

if "$gpu"; then
    [[ -d "$firmware" ]] || { printf 'Supply the R5 Adreno firmware directory.\n' >&2; exit 2; }
    firmware=$(realpath -e -- "$firmware")
elif [[ "$probe" = pcie ]]; then
    [[ -f "$firmware" ]] || { printf 'Supply the matching pci-pwrctrl-pwrseq.ko.\n' >&2; exit 2; }
    firmware=$(realpath -e -- "$firmware")
    test "${firmware##*/}" = pci-pwrctrl-pwrseq.ko
    LC_ALL=C readelf -h "$firmware" | grep -E 'Machine:.*AArch64' >/dev/null
    module_info=$(LC_ALL=C readelf -p .modinfo "$firmware")
    release=$(sed -n 's/.*vermagic=\([^ ]*\).*/\1/p' <<< "$module_info")
    if [[ -z "$release" ]] || ! grep -Eq '[[:space:]]depends=$' <<< "$module_info" ||
       ! LC_ALL=C grep -aF -- "Linux version $release " "$image" >/dev/null; then
        printf 'PCIe module dependencies or kernel release do not match the standalone payload.\n' >&2
        exit 2
    fi
elif [[ -n "$fw_name" ]]; then
    [[ -n "$firmware" ]] || { printf 'Supply the matching R5 firmware: %s\n' "$fw_name" >&2; exit 2; }
    firmware=$(realpath -e -- "$firmware")
    printf '%s  %s\n' "$fw_sha" "$firmware" | sha256sum -c -
elif [[ -n "$firmware" ]]; then
    printf 'Select a touchscreen DTB to include firmware.\n' >&2
    exit 2
fi

stage=$(mktemp -d "$(dirname -- "$output")/.tb371fc-display.XXXXXX")
trap 'rm -f -- "$stage"/{busybox,init,usb-init,display-smoke,probe,pattern,firmware,files,a650_gmu.bin,a650_sqe.fw,a650_zap.mdt,a650_zap.b00,a650_zap.b01,a650_zap.b02}; rmdir -- "$stage" 2>/dev/null || :' EXIT
cd "$stage"
mkdir payload
cp -- "$busybox" busybox
cp -- "$here/tb371fc-linux618-diagnostic-init.sh" usb-init
cp -- "$here/tb371fc-linux618-display-smoke.sh" display-smoke
cat > init <<'EOF'
#!/bin/busybox sh
bb=/bin/busybox
if "$bb" mount -t devtmpfs devtmpfs /dev; then
    "$bb" sh /bin/display-smoke &
else
    printf '<4>TB371FC USB gadget report: devtmpfs unavailable\n' > /dev/kmsg
fi
EOF
if [[ -n "$probe" ]]; then
    cp -- "$here/tb371fc-linux618-$probe-probe.sh" probe
    printf '"$bb" sh /bin/%s-probe &\n' "$probe" >> init
fi
printf '%s\n' 'exec "$bb" sh /bin/usb-init' >> init

python3 - <<'PY'
import struct

width = 2944
height = 1840
colors = (0xFFFFFF, 0xFFFF00, 0x00FFFF, 0x00FF00, 0xFF00FF, 0xFF0000, 0x0000FF, 0x000000)
assert width % len(colors) == 0
row = b''.join(struct.pack('<I', color) * (width // len(colors)) for color in colors)
with open('pattern', 'wb') as stream:
    stream.write(row * height)
PY

cat > files <<'EOF'
dir /bin 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /dev 0755 0 0
dir /test 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
file /init init 0755 0 0
file /bin/usb-init usb-init 0755 0 0
file /bin/display-smoke display-smoke 0755 0 0
file /bin/busybox busybox 0755 0 0
file /test/colorbars.xrgb8888 pattern 0444 0 0
EOF
if [[ -n "$probe" ]]; then
    printf 'file /bin/%s-probe probe 0755 0 0\n' "$probe" >> files
fi
if "$gpu"; then
    cp -- "$firmware/"{a650_gmu.bin,a650_sqe.fw,a650_zap.mdt,a650_zap.b00,a650_zap.b01,a650_zap.b02} .
    sha256sum -c "$here/../configs/tb371fc-r5-adreno.sha256"
    cat >> files <<'EOF'
dir /lib 0755 0 0
dir /lib/firmware 0755 0 0
dir /lib/firmware/qcom 0755 0 0
dir /lib/firmware/qcom/sm8250 0755 0 0
dir /lib/firmware/qcom/sm8250/lenovo 0755 0 0
dir /lib/firmware/qcom/sm8250/lenovo/tb371fc 0755 0 0
file /lib/firmware/qcom/a650_gmu.bin a650_gmu.bin 0444 0 0
file /lib/firmware/qcom/a650_sqe.fw a650_sqe.fw 0444 0 0
file /lib/firmware/qcom/sm8250/lenovo/tb371fc/a650_zap.mdt a650_zap.mdt 0444 0 0
file /lib/firmware/qcom/sm8250/lenovo/tb371fc/a650_zap.b00 a650_zap.b00 0444 0 0
file /lib/firmware/qcom/sm8250/lenovo/tb371fc/a650_zap.b01 a650_zap.b01 0444 0 0
file /lib/firmware/qcom/sm8250/lenovo/tb371fc/a650_zap.b02 a650_zap.b02 0444 0 0
EOF
elif [[ "$probe" = pcie ]]; then
    cp -- "$firmware" firmware
    printf 'file /test/pci-pwrctrl-pwrseq.ko firmware 0444 0 0\n' >> files
elif [[ -n "$fw_name" ]]; then
    cp -- "$firmware" firmware
    printf 'dir /lib 0755 0 0\ndir /lib/firmware 0755 0 0\nfile /lib/firmware/%s firmware 0444 0 0\n' \
        "$fw_name" >> files
fi

"$gen_cpio" -t 0 files | gzip -n -9 > payload/initramfs.cpio.gz
cp -- "$image" payload/Image
cp -- "$dtb" payload/board.dtb
printf '%s\n' 'console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect efi=noruntime acpi=off' > payload/cmdline
(
    cd payload
    sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS
    sha256sum -c SHA256SUMS
)
mv -nT -- payload "$output"
[[ ! -e payload ]] || { printf 'Output appeared during packaging: %s\n' "$output" >&2; exit 1; }
