#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
dtc -I dts -O dtb -o "$work/bt.dtb" "$root/PATCHSET/bt-qca6390-oem.dtsi"
dtc -I dtb -O dts -o "$work/bt.dts" "$work/bt.dtb"
grep -q 'status = "disabled"' "$work/bt.dts"
if grep -q 'qcom,qca6390-bt' "$root/PATCHSET/bt-qca6390-oem.dtsi"; then
	printf '候选里出现了未证实的 uart 绑定\n' >&2
	exit 4
fi
printf '没有可启用的蓝牙补丁。分类脚本确认传输之后才能写 uart 或平台节点。\n'
printf 'BT_BUILD_STATIC_OK\n'
