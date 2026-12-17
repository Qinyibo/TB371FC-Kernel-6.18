#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
dtc -I dts -O dtb -o "$work/audio.dtb" "$root/PATCHSET/oem-audio-facts.dtsi"
dtc -I dtb -O dts -o "$work/audio.dts" "$work/audio.dtb"
grep -q 'qcom,wsa881x' "$work/audio.dts"
grep -q 'qcom,wcd938x-codec' "$work/audio.dts"
if grep -q 'tfa9894' "$root/PATCHSET/oem-audio-facts.dtsi"; then
	printf '事实节点不应把未证实的 TFA9894 写成器件\n' >&2
	exit 4
fi
if grep -q 'status = "okay"' "$root/PATCHSET/oem-audio-facts.dtsi"; then
	printf '音频事实节点不能是 okay\n' >&2
	exit 5
fi
printf '没有可出声的声卡补丁。phandle 未解析前不编写码驱动。\n'
printf 'AUDIO_BUILD_STATIC_OK\n'
