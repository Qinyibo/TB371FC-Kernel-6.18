#!/usr/bin/env bash
# Add the TB371FC battery gauge to an existing ACK Android handoff payload.
set -euo pipefail

if (( $# != 4 )) && { (( $# != 7 )) || [[ $5 != --reuse-module ]]; }; then
    printf 'Usage: %s BASE_PAYLOAD KERNEL_OUT CLANG_BIN NEW_WORK_DIR [--reuse-module MODULE SHA256]\n' "$0" >&2
    exit 2
fi

base=$(realpath -e -- "$1")
kernel=$(realpath -e -- "$2")
export PATH="$(realpath -e -- "$3"):$PATH"
work=$(realpath -m -- "$4")
tools=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$tools/../.." && pwd)
bus=/soc@0/geniqup@9c0000/i2c@98c000
gauge=$bus/fuel-gauge@55
module=
if (( $# == 7 )); then
    module=$(realpath -e -- "$6")
    printf '%s  %s\n' "$7" "$module" | sha256sum -c -
fi

grep -Fxq 'CONFIG_FUEL_GAUGE_MM8013=m' "$kernel/.config"
test "$(fdtget -ts "$base/board.dtb" / compatible)" = 'lenovo,tb371fc qcom,sm8250'
test "$(fdtget -ts "$base/board.dtb" "$bus" status)" = disabled
test "$(fdtget -ts "$base/board.dtb" /soc@0/dma-controller@900000 status)" = okay

mkdir -- "$work"
mkdir -- "$work/payload"
if [[ -n $module ]]; then
    cp -- "$module" "$work/mm8013.ko"
else
    test "$(clang --version | sed -n '1p')" = "$(sed -n 's/^CONFIG_CC_VERSION_TEXT="\(.*\)"$/\1/p' "$kernel/.config")"
    module_dir=$work/drivers/power/supply
    mkdir -p -- "$module_dir"
    cp -- "$kernel/source/drivers/power/supply/mm8013.c" "$module_dir/"
    (cd -- "$work"; git apply "$repo/patches/peripherals/0003-power-supply-mm8013-recognize-tb371fc-pack-id.patch")
    printf 'obj-m := mm8013.o\n' > "$module_dir/Makefile"
    make -C "$kernel" M="$module_dir" ARCH=arm64 LLVM=1 -j2 modules
    llvm-strip --strip-debug -o "$work/mm8013.ko" "$module_dir/mm8013.ko"
fi
modprobe --dump-modversions "$work/mm8013.ko" > "$work/module-crcs.txt"
test -s "$work/module-crcs.txt"
awk 'FNR==NR {crc[$2]=$1; next} crc[$2]!=$1 {print; bad=1} END {exit bad}' \
    "$kernel/Module.symvers" "$work/module-crcs.txt"
test "$(modinfo -F vermagic "$work/mm8013.ko")" = \
    "$(modinfo -F vermagic "$kernel/drivers/power/supply/mm8013.ko")"
test -z "$(modinfo -F depends "$work/mm8013.ko")"

dtb=$work/payload/board.dtb
cp -- "$base/board.dtb" "$dtb"
fdtput -ts "$dtb" "$bus" status okay
fdtput -c "$dtb" "$gauge"
fdtput -ts "$dtb" "$gauge" compatible mitsumi,mm8013
fdtput -tx "$dtb" "$gauge" reg 55
cp -- "$dtb" "$work/reverted.dtb"
fdtput -r "$work/reverted.dtb" "$gauge"
fdtput -ts "$work/reverted.dtb" "$bus" status disabled
diff -u <(dtc -q -s -I dtb -O dts "$base/board.dtb") \
    <(dtc -q -s -I dtb -O dts "$work/reverted.dtb")

gzip -dc "$base/initramfs.cpio.gz" | cpio --quiet -i --to-stdout init > "$work/base-init"
python3 - "$work/base-init" "$work/init" <<'PY'
from pathlib import Path
import sys

base, out = (Path(arg) for arg in sys.argv[1:])
init = base.read_text()
anchors = [line for line in init.splitlines(keepends=True)
           if line.startswith("printf '<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC ")]
if len(anchors) != 1 or "/bin/mm8013.ko" in init:
    sys.exit("Expected one Android handoff and no MM8013 loader")
load = '''if "$bb" insmod /bin/mm8013.ko 2>/dev/kmsg; then
    sd_report 'MM8013 fuel-gauge module inserted'
else
    sd_report 'WARN: MM8013 fuel-gauge module load failed'
fi
'''
out.write_text(init.replace(anchors[0], load + anchors[0], 1))
PY
sh -n "$work/init"
python3 -B "$tools/repack-initramfs.py" "$base/initramfs.cpio.gz" \
    "$kernel/usr/gen_init_cpio" "$work/payload/initramfs.cpio.gz" \
    --replace "init=$work/init" --replace "bin/mm8013.ko=$work/mm8013.ko"
gzip -dc "$work/payload/initramfs.cpio.gz" | cpio --quiet -i --to-stdout bin/mm8013.ko > "$work/readback-mm8013.ko"
cmp "$work/mm8013.ko" "$work/readback-mm8013.ko"
cp -- "$base/Image" "$base/cmdline" "$base/memory-audit.json" "$work/payload/"
(cd -- "$work/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
