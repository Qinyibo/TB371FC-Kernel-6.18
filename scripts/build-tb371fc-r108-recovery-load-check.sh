#!/usr/bin/env bash
set -euo pipefail

mode=--load-only
reboot_helper=
cmdline='console=ttyMSM0,115200n8 androidboot.hardware=qcom androidboot.usbcontroller=a600000.dwc3 rdinit=/init loglevel=7 panic=0 raid=noautodetect efi=noruntime'
while (( $# )); do
    case "$1" in
        --handoff|--source-handoff)
            mode=$1
            shift
            # TrustZone refuses the msm_watchdog sysfs disable on R5. Keep the
            # 4.19 apps watchdog unprobed so nothing is left to bite after kexec.
            cmdline+=' watchdog_v2.enable=0'
            if [[ $mode = --source-handoff ]]; then
                cmdline+=' maxcpus=1'
                if [[ ${TB371FC_STAGE1_CAPTURE:-0} = 1 ]]; then
                    cmdline+=' tb371fc.capture-ram=1'
                fi
            fi
            ;;
        --reboot-helper)
            (( $# >= 2 )) || exit 2
            reboot_helper=$(realpath -e -- "$2")
            shift 2
            ;;
        --)
            shift
            break
            ;;
        *)
            break
            ;;
    esac
done
if (( $# != 8 )); then
    printf 'Usage: %s [--handoff|--source-handoff] Image recovery_a.img busybox gen_init_cpio mkbootimg-checkout kexec-sysroot payload-dir output.img\n' "$0" >&2
    exit 2
fi

project=$(cd -- "$(dirname -- "$0")/.." && pwd)
image=$(realpath -e -- "$1")
recovery=$(realpath -e -- "$2")
busybox=$(realpath -e -- "$3")
gen_cpio=$(realpath -e -- "$4")
mkbootimg=$(realpath -e -- "$5")
sysroot=$(realpath -e -- "$6")
payload=$(realpath -e -- "$7")
output=$(realpath -m -- "$8")

[[ ! -e "$output" && ! -L "$output" ]]
[[ $(od -An -tx1 -j56 -N4 "$image" | tr -d ' \n') == 41524d64 ]]
test "$(git -C "$mkbootimg" rev-parse HEAD)" = 167f905b0c2bf311fedb039e8b30840176750ae8
git -C "$mkbootimg" diff --exit-code HEAD -- mkbootimg.py unpack_bootimg.py
printf '%s  %s\n' \
    2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$recovery" \
    52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933 "$busybox" \
    cf22eb22823ff10b2723a9e097b335613c1481142bb9349d6de0f571b24c391c "$sysroot/sbin/kexec" \
    124e3f166bdc0be365eaa6dc59e415b876b0841a40463edd1b0e084b518bb7cd "$sysroot/usr/lib/ld-linux-aarch64.so.1" \
    2544e7902ec1bd3a68b526b6af427c34d2a98e56b9dbf8395b4b498dd2112cd6 "$sysroot/usr/lib/aarch64-linux-gnu/libc.so.6" \
    52a1d5c0cbffb3596c7f0636cb1af8e131e00eb77ff92d1353057d5161d420d3 "$sysroot/usr/lib/aarch64-linux-gnu/libz.so.1" \
    f2d3ad2bf0b61f6bc944cc37d7b6ab7f88d2582b41ff989ca164803f56cc5f20 "$sysroot/usr/lib/aarch64-linux-gnu/libgcc_s.so.1" \
    | sha256sum -c -

if [[ $mode = --source-handoff ]]; then
    test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$output")")" = ext4
    grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
    TMPDIR=$(dirname -- "$output")
    export TMPDIR
fi
stage=$(mktemp -d)
trap 'rm -f -- "$stage"/{busybox,init,usb-init,load-check,tb371fc-reboot,kexec,ld-linux,libc,libz,libgcc,files,ramdisk.cpio.gz,recovery.img} "$stage"/stock/{kernel,ramdisk,dtb,dtb-cnss-disabled,recovery_dtbo,second} "$stage"/payload/{Image,board.dtb,initramfs.cpio.gz,cmdline,SHA256SUMS}; rmdir -- "$stage/stock" "$stage/payload" "$stage" 2>/dev/null || :' EXIT
cd "$stage"
mkdir stock
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$recovery" --out stock
printf '%s  %s\n' \
    cb0f50f13fd70b5dcd0b12d330ae09d070ae4d6f20f4873b1a9815883726ee0e stock/dtb \
    fddb6b6a128341c83679e5154520c0ba73cfd3728399acb8c92108c6d211bdf6 stock/recovery_dtbo \
    | sha256sum -c -

mkdir payload
cp -- "$payload/"{Image,board.dtb,initramfs.cpio.gz,cmdline} payload/
dtb=stock/dtb
loader=$project/scripts/tb371fc-r108-kexec-load-check.sh
loader_arg=$mode
if [[ $mode = --source-handoff ]]; then
    python3 "$project/scripts/verify-tb371fc-linux618-source.py" \
        payload/Image payload/board.dtb "$payload/memory-audit.json" \
        --display "${TB371FC_SOURCE_DISPLAY:-none}"
    cp -- "$payload/SHA256SUMS" payload/
    python3 "$project/scripts/set-tb371fc-r108-cnss-dtb.py" stock/dtb stock/dtb-cnss-disabled
    dtb=stock/dtb-cnss-disabled
    loader=$project/scripts/tb371fc-r108-source-handoff.sh
    loader_arg=
else
    cat > payload/SHA256SUMS <<'EOF'
6a9f71e03455c897085b64d01806661e88adf853394c8fb49ce5c43a2d836248  Image
27848546eba53cb0525ea9a2e7e2fe18e2e90ae7c03ae2b5cca78edf676f65d2  board.dtb
28955e465173a6cc7fc48d858b6a386e8a91586c72bb9285dac44d774bdaede5  initramfs.cpio.gz
d61b4f6d5a34a6117cb8bc86e2bdd2ca3184ee1ef655ae3aa031a119a778c840  cmdline
EOF
fi
(cd payload; sha256sum -c SHA256SUMS)

{
    printf '%s\n' '#!/bin/busybox sh'
    if [[ $mode = --source-handoff ]]; then
        if [[ -n $reboot_helper ]]; then
            printf '%s\n' '(/bin/busybox sleep 140; /bin/tb371fc-reboot; /bin/busybox reboot -f) &'
        else
            printf '%s\n' '(/bin/busybox sleep 140; /bin/busybox reboot -f) &'
        fi
    fi
    printf '%s\n' "/bin/busybox sh /bin/load-check ${loader_arg:+$loader_arg }&" \
        'exec /bin/busybox sh /bin/usb-init'
} > init
cp -- "$busybox" busybox
sed -e 's/TB371FC-LINUX618-DIAG/TB371FC-R108-STAGE1/g' \
    -e 's/TB371FC LINUX618 diagnostics/TB371FC R108 recovery diagnostics/g' \
    "$project/scripts/tb371fc-linux618-diagnostic-init.sh" > usb-init
cp -- "$loader" load-check
cp -- "$sysroot/sbin/kexec" kexec
cp -L -- "$sysroot/usr/lib/ld-linux-aarch64.so.1" ld-linux
cp -L -- "$sysroot/usr/lib/aarch64-linux-gnu/libc.so.6" libc
cp -L -- "$sysroot/usr/lib/aarch64-linux-gnu/libz.so.1" libz
cp -L -- "$sysroot/usr/lib/aarch64-linux-gnu/libgcc_s.so.1" libgcc

cat > files <<'EOF'
dir /bin 0755 0 0
dir /sbin 0755 0 0
dir /lib 0755 0 0
dir /lib/aarch64-linux-gnu 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /dev 0755 0 0
dir /payload 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
file /init init 0755 0 0
file /bin/busybox busybox 0755 0 0
file /bin/usb-init usb-init 0755 0 0
file /bin/load-check load-check 0755 0 0
file /sbin/kexec kexec 0755 0 0
file /lib/ld-linux-aarch64.so.1 ld-linux 0755 0 0
file /lib/aarch64-linux-gnu/libc.so.6 libc 0644 0 0
file /lib/aarch64-linux-gnu/libz.so.1 libz 0644 0 0
file /lib/aarch64-linux-gnu/libgcc_s.so.1 libgcc 0644 0 0
file /payload/Image payload/Image 0444 0 0
file /payload/board.dtb payload/board.dtb 0444 0 0
file /payload/initramfs.cpio.gz payload/initramfs.cpio.gz 0444 0 0
file /payload/cmdline payload/cmdline 0444 0 0
file /payload/SHA256SUMS payload/SHA256SUMS 0444 0 0
EOF
if [[ -n $reboot_helper ]]; then
    cp -- "$reboot_helper" tb371fc-reboot
    printf '%s\n' 'file /bin/tb371fc-reboot tb371fc-reboot 0755 0 0' >> files
    touch -d '@0' -- tb371fc-reboot
fi
# Linux 4.19 gen_init_cpio copies the mtime of each regular file.
touch -d '@0' -- busybox init usb-init load-check kexec ld-linux libc libz libgcc payload/*
"$gen_cpio" -t 0 files | gzip -n -9 > ramdisk.cpio.gz

python3 -B "$mkbootimg/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 99.87.36 --os_patch_level 2099-12 \
    --cmdline "$cmdline" \
    --kernel "$image" --ramdisk ramdisk.cpio.gz --dtb "$dtb" \
    --recovery_dtbo stock/recovery_dtbo --output recovery.img

test "$(stat -c %s recovery.img)" -le "$(stat -c %s "$recovery")"
python3 -B "$project/scripts/inspect-boot-v2.py" recovery.img
(cd "$stage"; rm -f -- stock/dtb-cnss-disabled)
(set -o noclobber; cat recovery.img > "$output")
sha256sum -- "$output"
