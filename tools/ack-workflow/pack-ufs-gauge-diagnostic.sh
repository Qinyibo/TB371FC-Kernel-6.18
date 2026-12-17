#!/bin/bash
# Add the missing MM8013 load step to the reviewed 229 diagnostic.
set -euo pipefail

if (( $# != 4 )) && { (( $# != 5 )) || [[ $5 != --probe-only ]]; }; then
    echo "Usage: $0 TEST_229_IMAGE KERNEL_OUT MKBOOTIMG_DIR NEW_OUTPUT [--probe-only]" >&2
    exit 2
fi
image_name=test-230.img
if (( $# == 5 )); then
    image_name=test-231.img
fi
base=$(realpath -e -- "$1")
kernel=$(realpath -e -- "$2")
mkbootimg=$(realpath -e -- "$3")
out=$(realpath -m -- "$4")
tools=$(cd -- "$(dirname -- "$0")" && pwd)
printf '%s  %s\n' e0ea89c87790c9d6c17d8cb6a0cd5ab6dfcd1bff97c9a33345fd5b327fc88e58 "$base" | sha256sum -c
test ! -e "$out"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$base" --out base > before.header
cmp base/kernel "$kernel/arch/arm64/boot/Image"
gauge=/soc@0/geniqup@9c0000/i2c@98c000/fuel-gauge@55
test "$(fdtget -ts base/dtb "$gauge" compatible)" = 'mitsumi,mm8013'
test "$(fdtget -tx base/dtb "$gauge" reg)" = '55'

gzip -dc base/ramdisk | cpio --quiet -i --to-stdout bin/mm8013.ko > mm8013.ko
printf '%s  %s\n' 0a7946a9fea0f6bc1af71405b6a1a3dfda01fe2be1daa6e29b7ffab2453bcd44 mm8013.ko | sha256sum -c
test "$(modinfo -F vermagic mm8013.ko | cut -d ' ' -f 1)" = "$(cat "$kernel/include/config/kernel.release")"
test -z "$(modinfo -F depends mm8013.ko)"
modprobe --show-modversions mm8013.ko > mm8013.versions
test -s mm8013.versions
awk 'NR == FNR {crc[$2]=tolower($1); next}
    tolower($1) != crc[$2] {print "Module CRC mismatch:", $2; bad=1}
    END {exit bad}' "$kernel/Module.symvers" mm8013.versions

gzip -dc base/ramdisk | cpio --quiet -i --to-stdout init > before.init
python3 - "$image_name" <<'PY'
from pathlib import Path
import sys

anchor = "log 'TB371FC_NATIVE_FIRSTSTAGE_HANDOFF Android init with UFS read-only'\n"
load = '''if "$bb" timeout -s KILL 4 "$bb" insmod /bin/mm8013.ko; then
    log 'TB371FC_NATIVE_FUEL_GAUGE_MODULE_LOADED'
else
    log 'TB371FC_NATIVE_FUEL_GAUGE_MODULE_FAILED'
fi
'''
init = Path("before.init").read_text()
if init.count(anchor) != 1 or "/bin/mm8013.ko" in init:
    raise SystemExit("Unexpected 229 first-stage init")
if sys.argv[1] == "test-231.img":
    prepared = "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'\n"
    if init.count(prepared) != 1:
        raise SystemExit("Expected one UFS write-lock checkpoint")
    init = init.split(prepared, 1)[0] + prepared + load + '''gauge=/sys/class/power_supply/mm8013
for attempt in 1 2 3 4 5; do
    if [ -r "$gauge/present" ]; then
        for prop in present capacity voltage_now temp status current_now; do
            [ -r "$gauge/$prop" ] || continue
            read -r value < "$gauge/$prop" || continue
            log "TB371FC_NATIVE_FUEL_GAUGE $prop=$value"
        done
        log "TB371FC_NATIVE_FUEL_GAUGE driver=$("$bb" readlink -f /sys/bus/i2c/devices/3-0055/driver)"
    fi
    "$bb" sleep 1
done
abort_transfer 'TB371FC_NATIVE_FUEL_GAUGE_PROBE_DONE'
stop 'fuel gauge return unexpectedly returned'
'''
else:
    init = init.replace(anchor, load + anchor, 1)
Path("init").write_text(init)
PY
sh -n init
python3 -B "$tools/repack-initramfs.py" base/ramdisk "$kernel/usr/gen_init_cpio" ramdisk.gz --replace "init=$work/init"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mkbootimg/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output "$image_name"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$image_name" --out after > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp base/kernel after/kernel
cmp base/dtb after/dtb
cmp ramdisk.gz after/ramdisk
for image in base after; do
    mkdir "$image/root"
    (cd "$image/root"; gzip -dc ../ramdisk | cpio --quiet -idm --no-absolute-filenames)
done
cmp init after/root/init
diff -qr --no-dereference --exclude=init --exclude=dev base/root after/root
for image in base after; do
    (cd "$image/root"; find . -printf '%P %y %m %U %G %l\n' | LC_ALL=C sort) > "$image.files"
    (cd "$image/root"; find . \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$image.devices"
done
cmp base.files after.files
cmp base.devices after.devices
test "$(stat -c %s "$image_name")" -le 104857600
mkdir -- "$out"
install -m0644 "$image_name" after.header mm8013.versions "$out/"
diff -u before.init init > "$out/init.diff" || test "$?" -eq 1
(cd "$out"; sha256sum "$image_name" > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
