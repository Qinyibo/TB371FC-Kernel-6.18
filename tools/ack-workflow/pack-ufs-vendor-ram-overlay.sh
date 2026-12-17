#!/bin/bash
set -euo pipefail
if [[ $# != 6 ]]; then
    echo "Usage: $0 TEST_230_IMAGE KERNEL_OUT MKBOOTIMG_DIR VENDOR_RAM_LAYER EXPECTED_LAYER_SHA256 OUTPUT_DIR" >&2
    exit 2
fi
img=$(realpath -e -- "$1")
k=$(realpath -e -- "$2")
mk=$(realpath -e -- "$3")
layer=$(realpath -e -- "$4")
layer_sha=$5
[[ $layer_sha =~ ^[a-f0-9]{64}$ ]]
out=$(realpath -e -- "$6")
tools=$(cd -- "$(dirname -- "$0")" && pwd)
test ! -e "$out/test-233.img"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
printf '%s  %s\n' e4474df899bb22bc531264c916fdeb0f5c5e9c493e386f1f84df83a6fc9e4dec "$img" | sha256sum -c
printf '%s  %s\n' "$layer_sha" "$layer" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$img" --out base > before.header
cmp base/kernel "$k/arch/arm64/boot/Image"
ko="$k/fs/overlayfs/overlay.ko"
test "$(modinfo -F vermagic "$ko" | cut -d ' ' -f 1)" = "$(cat "$k/include/config/kernel.release")"
test -z "$(modinfo -F depends "$ko")"
modprobe --show-modversions "$ko" > overlay.versions
test -s overlay.versions
awk 'NR == FNR {crc[$2]=tolower($1); next}
    tolower($1) != crc[$2] {print "Module CRC mismatch:", $2; bad=1}
    END {exit bad}' "$k/Module.symvers" overlay.versions

cp base/dtb board.dtb
fstab=/firmware/android/fstab
: > fstab.tb371fc
for name in $(fdtget -l base/dtb "$fstab"); do
    node="$fstab/$name"
    case "$name" in misc|metadata|vendor|system) ;; *) exit 2 ;; esac
    source=$(fdtget -ts base/dtb "$node" dev)
    type=$(fdtget -ts base/dtb "$node" type)
    options=$(fdtget -ts base/dtb "$node" mnt_flags)
    flags=$(fdtget -ts base/dtb "$node" fsmgr_flags)
    if [[ $name == misc && $flags == defaults ]]; then flags=first_stage_mount; fi
    if ! mount=$(fdtget -ts base/dtb "$node" mnt_point 2>/dev/null); then
        mount="/$name"
    fi
    test "$mount" = "/$name"
    printf '%s %s %s %s %s\n' "$source" "$mount" "$type" "$options" "$flags" >> fstab.tb371fc
done
test "$(wc -l < fstab.tb371fc)" = 4
awk 'NF != 5 {exit 1}' fstab.tb371fc
printf '%s\n' 'tb371fc-vendor-ram /vendor overlay ro,lowerdir=/postinstall:/vendor first_stage_mount' >> fstab.tb371fc
fdtput -r board.dtb "$fstab"
if fdtget -l board.dtb "$fstab" >/dev/null 2>&1; then exit 1; fi
for property in gpio-reserved-ranges wakeup-parent; do
    test "$(fdtget -tx board.dtb /soc@0/pinctrl@f100000 "$property")" = \
         "$(fdtget -tx base/dtb /soc@0/pinctrl@f100000 "$property")"
done

gzip -dc base/ramdisk | cpio --quiet -i --to-stdout init > before.init
python3 -B - <<'PY'
from pathlib import Path

anchor = "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'\n"
addition = '''overlay_loop=/sys/class/block/loop5
[ ! -e "$overlay_loop/loop/backing_file" ] || abort_transfer 'vendor overlay loop already in use'
IFS=: read -r overlay_major overlay_minor < "$overlay_loop/dev" || abort_transfer 'vendor overlay loop missing'
[ "$overlay_major" = 7 ] || abort_transfer 'vendor overlay loop identity mismatch'
"$bb" mknod -m 0600 /dev/tb371fc-vendor-loop b "$overlay_major" "$overlay_minor" || abort_transfer 'vendor overlay mknod failed'
"$bb" losetup -r /dev/tb371fc-vendor-loop /bin/vendor-overlay.erofs || abort_transfer 'vendor overlay loop setup failed'
read -r overlay_ro < "$overlay_loop/ro" || abort_transfer 'vendor overlay cannot confirm read-only state'
[ "$overlay_ro" = 1 ] || abort_transfer 'vendor overlay loop is writable'
"$bb" mkdir -p /postinstall || abort_transfer 'vendor overlay mountpoint failed'
"$bb" mount -t erofs -o ro,nosuid,nodev,noexec /dev/tb371fc-vendor-loop /postinstall || abort_transfer 'vendor overlay staging mount failed'
"$bb" timeout -s KILL 4 "$bb" insmod /bin/overlay.ko || abort_transfer 'overlayfs module load failed'
log 'TB371FC_NATIVE_VENDOR_RAM_LAYER_MOUNTED'
'''
before = Path("before.init").read_text()
if before.count(anchor) != 1 or "/dev/tb371fc-vendor-loop" in before:
    raise SystemExit("Unexpected 230 init checkpoint")
Path("init").write_text(before.replace(anchor, anchor + addition, 1))
PY
sh -n init
python3 -B "$tools/repack-initramfs.py" base/ramdisk "$k/usr/gen_init_cpio" ramdisk.gz \
    --replace "init=$work/init" --replace "bin/overlay.ko=$ko" --replace "bin/vendor-overlay.erofs=$layer" --replace "fstab.tb371fc=$work/fstab.tb371fc"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb board.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-233.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-233.img --out after > after.header
diff -u <(sed '/^ramdisk size:/d; /^dtb size:/d' before.header) <(sed '/^ramdisk size:/d; /^dtb size:/d' after.header)
cmp base/kernel after/kernel
cmp board.dtb after/dtb
cmp ramdisk.gz after/ramdisk
mkdir old new
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
(cd new; gzip -dc ../after/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp "$ko" new/bin/overlay.ko
cmp "$layer" new/bin/vendor-overlay.erofs
cmp init new/init
cmp fstab.tb371fc new/fstab.tb371fc
diff -qr --no-dereference --exclude=init --exclude=dev --exclude=overlay.ko --exclude=vendor-overlay.erofs --exclude=fstab.tb371fc old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-233.img)" -le 104857600
install -m0644 test-233.img overlay.versions fstab.tb371fc after.header "$out/"
diff -u before.init init > "$out/init.diff" || test "$?" -eq 1
(cd "$out"; sha256sum test-233.img > boot.sha256; sha256sum -c boot.sha256; cat boot.sha256)
