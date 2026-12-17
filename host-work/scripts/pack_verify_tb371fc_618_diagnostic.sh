#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
project=$here/TB371FC-Kernel-Evolution
root=/var/tmp/tb371fc-evolution-6.18.64/diagnostic
out=$root/out
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
busybox=/var/tmp/tb371fc-ack16-smoke/diagnostic-tools/root/usr/bin/busybox
origin=/mnt/d/TB371FC-release/tb371fc-last-20261116/boot.img
published=$here/../outputs/tb371fc-linux618-diagnostic
kernel=$out/arch/arm64/boot/Image
gen_cpio=$out/usr/gen_init_cpio
run=$(mktemp -d "$root/pack-check.XXXXXX")
mkdir "$run/first" "$run/repeat"

for symbol in PSTORE PSTORE_RAM PSTORE_CONSOLE; do
    grep -Fx "CONFIG_$symbol=y" "$out/.config"
done
if grep -Eq '^CONFIG_(PSTORE_BLK|EFI_VARS_PSTORE|MODULES)=[ym]' "$out/.config"; then
    echo 'Block/EFI pstore or module loading is enabled in the output config.' >&2
    exit 1
fi

ff=tb371fc-linux618-diagnostic
bash -n "$project/scripts/build-$ff.sh"
dash -n "$project/scripts/$ff-init.sh"
python3 "$project/scripts/test-$ff-init.py" "$project/scripts/$ff-init.sh"

for profile in usb2 usb2-ufs; do
    dtb=$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-$profile.dtb
    name=tb371fc-linux618-$profile-diag.img
    for copy in first repeat; do
        bash "$project/scripts/build-$ff.sh" "$kernel" "$dtb" "$busybox" "$gen_cpio" \
            "$mkbootimg" "$run/$copy/$name"
    done
    cmp "$run/first/$name" "$run/repeat/$name"
    printf 'PASS identical package bytes for %s\n' "$name"
    python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$run/first/$name" --out "$run/$profile"
    cmp "$run/$profile/kernel" "$kernel"
    cmp "$run/$profile/dtb" "$dtb"
    mkdir "$run/$profile/initramfs"
    (cd "$run/$profile/initramfs"; gzip -dc ../ramdisk | cpio -id --no-absolute-filenames 'init' 'bin/busybox')
    cmp "$run/$profile/initramfs/init" "$project/scripts/$ff-init.sh"
    cmp "$run/$profile/initramfs/bin/busybox" "$busybox"
    printf 'PASS independent unpacking matched Image, DTB, init and BusyBox for %s\n' "$name"
done
cmp "$run/usb2/ramdisk" "$run/usb2-ufs/ramdisk"

python3 - "$origin" "$run/first" <<'PY'
from pathlib import Path
import struct
import sys

origin, folder = map(Path, sys.argv[1:])

def header(path):
    with path.open('rb') as stream:
        return stream.read(4096)

def geometry(data):
    return tuple(struct.unpack_from('<I', data, n)[0] for n in (12, 20, 28, 32, 36, 40, 44)) + (
        struct.unpack_from('<Q', data, 1652)[0],
    )

baseline = header(origin)
for image in sorted(folder.glob('*.img')):
    data = header(image)
    assert data[:8] == b'ANDROID!' and geometry(data) == geometry(baseline)
    assert image.stat().st_size < origin.stat().st_size
    print(f'PASS {image.name}: boot v2 header geometry matches R5, {image.stat().st_size} bytes')
for image in (origin, *sorted(folder.glob('*.img'))):
    with image.open('rb') as stream:
        stream.seek(4096)
        arm64 = stream.read(64)
    assert arm64[56:60] == b'ARMd', image
    text_offset, image_size, flags = struct.unpack_from('<QQQ', arm64, 8)
    print(f'{image.name} ARM64 text_offset={text_offset:#x}, image_size={image_size:#x}, flags={flags:#x}')
PY

boot_symbols=$run/boot-symbols.txt
llvm-nm-21 "$out/vmlinux" > "$boot_symbols"
for symbol in dwc3_qcom_probe dwc3_probe acm_alloc_instance \
              qcom_snps_hsphy_probe ufs_qcom_probe qmp_ufs_probe; do
    grep -Eq "[[:space:]]$symbol$" "$boot_symbols"
    printf 'linked: %s\n' "$symbol"
done

mkdir -p "$published"
for file in "$run/first/"*.img; do
    target=$published/${file##*/}
    if [[ -e "$target" ]]; then
        cmp "$file" "$target"
    else
        cp --no-clobber -- "$file" "$target"
    fi
done
(cd "$published"; sha256sum tb371fc-linux618-usb2-diag.img tb371fc-linux618-usb2-ufs-diag.img > SHA256SUMS; sha256sum -c SHA256SUMS)
printf 'Local output: %s\n' "$published"
