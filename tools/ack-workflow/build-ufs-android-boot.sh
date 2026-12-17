#!/bin/bash
# Build and read back a boot-v2 image for the normal Android first-stage path.
set -euo pipefail

if [[ $# != 7 ]]; then
    echo "Usage: $0 KERNEL_OUT FIRST_STAGE_INIT FSTAB DTB CMDLINE MKBOOTIMG_DIR NEW_OUTPUT" >&2
    exit 2
fi
kernel=$(realpath -e -- "$1")
init=$(realpath -e -- "$2")
fstab=$(realpath -e -- "$3")
dtb=$(realpath -e -- "$4")
cmdline=$(realpath -e -- "$5")
mkbootimg=$(realpath -e -- "$6")
output=$7
release=$(cat "$kernel/include/config/kernel.release")
module_dir="/lib/modules/$release"
image="$kernel/arch/arm64/boot/Image"

readelf -h "$init" | grep -F AArch64
headers=$(readelf -l "$init")
if grep -qF INTERP <<< "$headers"; then
    echo "First-stage init must be independent of the system linker" >&2
    exit 1
fi
for option in BLK_DEV_DM DM_VERITY EFI_PARTITION EROFS_FS PHY_QCOM_QMP_UFS SCSI_UFS_QCOM; do
    grep -Fx "CONFIG_$option=y" "$kernel/.config"
done
test -s "$kernel/Module.symvers"
test "$(fdtget -tx "$dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
fdtget -tx "$dtb" /soc@0/pinctrl@f100000 wakeup-parent

mkdir -- "$output"
output=$(realpath -e -- "$output")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
ln -s -- "$init" "$work/init"
ln -s -- "$fstab" "$work/fstab.tb371fc"
cat > "$work/files" <<EOF
file /init init 0755 0 0
file /fstab.tb371fc fstab.tb371fc 0644 0 0
dir /lib 0755 0 0
dir /lib/modules 0755 0 0
dir $module_dir 0755 0 0
EOF
: > "$work/modules.load"
: > "$work/modules.dep"
: > "$work/modules.alias"
: > "$work/modules.softdep"
for module in drivers/video/backlight/tb371fc-ktz8866.ko \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko; do
    file="$kernel/$module"
    name=$(basename "$module")
    vermagic=$(modinfo -F vermagic "$file")
    test "$release" = "$(cut -d ' ' -f 1 <<< "$vermagic")"
    test -z "$(modinfo -F depends "$file")"
    modprobe --show-modversions "$file" > "$work/module.versions"
    test -s "$work/module.versions"
    awk 'NR == FNR { crc[$2] = tolower($1); next }
        tolower($1) != crc[$2] { print "Module CRC differs for " $2 > "/dev/stderr"; failed=1 }
        END { if (failed) exit 1 }' "$kernel/Module.symvers" "$work/module.versions"
    printf '%s\n' "$name" >> "$work/modules.load"
    printf '%s:\n' "$name" >> "$work/modules.dep"
    ln -s -- "$file" "$work/$name"
    printf 'file %s/%s %s 0644 0 0\n' "$module_dir" "$name" "$name" >> "$work/files"
    sha256sum "$file"
done
for name in modules.load modules.dep modules.alias modules.softdep; do
    printf 'file %s/%s %s 0644 0 0\n' "$module_dir" "$name" "$name" >> "$work/files"
done

(cd "$work"; "$kernel/usr/gen_init_cpio" -t 0 files) | gzip -n -9 > "$work/ramdisk.cpio.gz"
python3 -B "$mkbootimg/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 16.0.0 --os_patch_level 2026-01 \
    --cmdline "$(cat "$cmdline")" --kernel "$image" --ramdisk "$work/ramdisk.cpio.gz" \
    --dtb "$dtb" --output "$work/boot.img"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/boot.img" \
    --out "$work/readback" | tee "$output/boot-header.txt"
cmp "$image" "$work/readback/kernel"
cmp "$dtb" "$work/readback/dtb"
cmp "$work/ramdisk.cpio.gz" "$work/readback/ramdisk"
mkdir "$work/readback/root"
(cd "$work/readback/root"; gzip -dc ../ramdisk | cpio --quiet -idm --no-absolute-filenames)
while read -r type name source _; do
    [[ $type != file ]] || cmp "$work/$source" "$work/readback/root$name"
done < "$work/files"
test "$(stat -c %a "$work/readback/root/init")" = 755
test "$(stat -c %s "$work/boot.img")" -le 100663296
install -m 0644 "$work/boot.img" "$output/boot.img"
(cd "$output"; sha256sum boot.img > SHA256SUMS; sha256sum -c SHA256SUMS)
