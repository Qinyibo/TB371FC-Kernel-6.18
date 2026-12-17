#!/usr/bin/env bash
set -uo pipefail
K=/var/tmp/tb371fc-los23-local-20261128/kernel
OUT=${1:-/var/tmp/tb371fc-los23-local-20261128/nbd-probe}
mkdir -p "$OUT"
exec > >(tee "$OUT/kbuild.log") 2>&1

echo "== kernel tree =="
ls -l "$K" | head -20
read -r link < <(readlink -f "$K/source" 2>/dev/null) || true
echo "source -> ${link:-none}"
echo "-- config bits:"
grep -E 'CONFIG_CC_IS_CLANG|CONFIG_CC_VERSION_TEXT|CONFIG_LOCALVERSION|CONFIG_MODULES=|CONFIG_MODULE_SIG|CONFIG_BLK_DEV_NBD|CONFIG_USB_CONFIGFS_NCM' "$K/.config"
echo "-- Module.symvers:"
ls -l "$K/Module.symvers" "$K/vmlinux.symvers" 2>/dev/null
echo "-- modules built in tree:"
find "$K" -name '*.ko' 2>/dev/null | head -5
echo "-- scripts/basic etc:"
ls "$K/scripts/mod/modpost" "$K/scripts/basic/fixdep" 2>/dev/null

echo
echo "== existing external modules (for reference vermagic) =="
for ko in /var/tmp/tb371fc-los23-local-20261128/local-test-082-diag/*.ko; do
  echo "-- $ko"
  /var/tmp/tb371fc-los23-local-20261128/../../usr/bin/true 2>/dev/null || true
  strings "$ko" | grep -m1 -E '^vermagic=' || true
done

echo
echo "== compilers =="
for c in clang clang-21 ld.lld aarch64-linux-gnu-gcc; do printf '%s: ' "$c"; command -v "$c" || echo MISSING; done
clang --version 2>/dev/null | head -2
echo "-- llvm tools:"
ls /usr/lib/llvm-*/bin/ 2>/dev/null | head -5

echo
echo "== module source =="
ls -l "$K/drivers/block/nbd.c" 2>/dev/null
grep -nE 'module_init|NBD_SET_SIZE|NBD_DO_IT' "$K/drivers/block/nbd.c" | head -5
