#!/bin/sh
# 把 GKI first-stage 模块目录转成 gen_init_cpio 的文件清单片段。
#
# 用途：TB371FC 的 boot.img 是 header v2 + 自带 ramdisk（无 vendor_boot 参与），
# 平台驱动模块化后，clk/pinctrl/icc/smmu/ufs 这些模块必须在 ramdisk 里，
# 否则 first-stage init 连 /system、/vendor 都挂不上。
#
# 用法：
#   scripts/third-party/ramdisk-gki-modules.sh \
#       out-package/vendor_boot/lib/modules \
#       work/ramdisk.files >> work/ramdisk.files.gki
#   cat work/ramdisk.files.gki >> work/ramdisk.files
#   $KERNEL_OUT/usr/gen_init_cpio -t 0 work/ramdisk.files | gzip -n -9 > ramdisk-ufs.cpio.gz
#
# 目录布局（与现有 /lib/modules/{wlan,adsp,venus} 一致）：
#   /lib/modules/gki/*.ko
#   /lib/modules/gki/modules.load
#   /lib/modules/gki/modules.dep

set -eu

MOD_DIR=${1:?usage: $0 <first-stage-module-dir> [mount-prefix]}
PREFIX=${2:-/lib/modules}

test -d "$MOD_DIR" || { echo "not a directory: $MOD_DIR" >&2; exit 1; }
test -f "$MOD_DIR/modules.load" || { echo "missing modules.load in $MOD_DIR" >&2; exit 1; }

echo "dir $PREFIX 0755 0 0"
echo "file $PREFIX/modules.load $MOD_DIR/modules.load 0644 0 0"
if [ -f "$MOD_DIR/modules.dep" ]; then
    echo "file $PREFIX/modules.dep $MOD_DIR/modules.dep 0644 0 0"
fi

count=0
for ko in "$MOD_DIR"/*.ko; do
    test -f "$ko" || continue
    echo "file $PREFIX/$(basename "$ko") $ko 0644 0 0"
    count=$((count + 1))
done

echo "GKI first-stage: $count modules -> $PREFIX" >&2
