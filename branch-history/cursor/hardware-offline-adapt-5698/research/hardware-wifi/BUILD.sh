#!/usr/bin/env bash
# 离线静态构建检查。没有 ACK 源码树时只做 dtc，不假装编译通过。
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")" && pwd)
patchset=$root/PATCHSET
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

cat "$patchset/stub-labels.dtsi" "$patchset/sm8250-lenovo-tb371fc-qca6390.dtsi" > "$work/wifi-in.dts"
gcc -E -P -x assembler-with-cpp -I "$patchset" \
	-include "$patchset/gpio-active.h" \
	-o "$work/wifi.dts" \
	"$work/wifi-in.dts"

dtc -I dts -O dtb -o "$work/wifi.dtb" "$work/wifi.dts"
dtc -I dtb -O dts -o "$work/wifi.back.dts" "$work/wifi.dtb"

grep -q 'pci17cb,1101' "$work/wifi.back.dts"
grep -q 'gpio20' "$work/wifi.back.dts"
grep -q 'qcom,qca6390-pmu' "$work/wifi.back.dts"

if [[ -n "${ACK_SRC:-}" ]]; then
	kexec=$ACK_SRC/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-source.dts
	if [[ ! -f "$kexec" ]]; then
		printf 'ACK_SRC 已设置，但没有 %s\n' "$kexec" >&2
		exit 3
	fi
	missing=0
	for label in vreg_s6a vreg_s8c vreg_s5a vreg_s4a vreg_l5a vreg_l9a pcie0 pcie0_phy pcieport0 tlmm; do
		if ! grep -q "$label" "$kexec" && ! grep -R -q -F "$label" "$ACK_SRC/arch/arm64/boot/dts/qcom"; then
			printf '缺少标签 %s\n' "$label" >&2
			missing=1
		fi
	done
	if [[ "$missing" -ne 0 ]]; then
		printf '停止：不要换用其它 870 的供电标签。\n' >&2
		exit 4
	fi
	printf 'ACK_SRC 标签检查通过。本脚本不编译 Image。\n'
else
	printf '未设置 ACK_SRC：dtc 只证明片段语法。不是 dtbs_check，不是编译通过。\n'
fi

printf 'WIFI_BUILD_STATIC_OK\n'
