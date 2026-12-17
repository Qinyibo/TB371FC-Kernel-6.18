#!/usr/bin/env bash
# 只读。不 rfkill，不 hciattach，不写 GPIO。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN bt-classifier\n'
	exit 0
fi

if [[ ! -r /proc/cmdline ]]; then
	printf 'NOT_ON_DEVICE\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-bt-class.txt}
mkdir -p "$(dirname "$out")"

hci=0
if [[ -d /sys/class/bluetooth/hci0 ]]; then
	hci=1
fi

{
	printf 'hci0=%s\n' "$hci"
	if [[ -d /sys/class/rfkill ]]; then
		for node in /sys/class/rfkill/rfkill*; do
			[[ -e "$node/name" ]] || continue
			printf 'rfkill %s name=%s type=%s state=%s\n' \
				"$(basename "$node")" \
				"$(cat "$node/name")" \
				"$(cat "$node/type" 2>/dev/null || true)" \
				"$(cat "$node/state" 2>/dev/null || true)"
		done
	else
		printf 'rfkill=absent\n'
	fi
	printf 'ttyHS:\n'
	find /sys/class/tty \( -name 'ttyHS*' -o -name 'ttyMSM*' \) 2>/dev/null | sort || true
	printf 'dmesg:\n'
	dmesg 2>/dev/null | grep -E 'hci|Bluetooth|btqca|qca,qca6390|qcom,qca6390-bt' | tail -n 40 || true
	if command -v service >/dev/null 2>&1; then
		printf 'android_services:\n'
		service list 2>/dev/null | grep -i bluetooth || true
	fi
} >"$out"

if [[ "$hci" -eq 0 ]]; then
	printf 'class=KERNEL_NO_HCI\n' | tee -a "$out"
	printf 'note=没有 hci0。这是内核/固件/设备树问题，不要先改 Android 蓝牙开关。\n' | tee -a "$out"
else
	printf 'class=HCI_PRESENT\n' | tee -a "$out"
	printf 'note=hci0 已在。若设置仍不可用，再看 service list 里的 bluetooth。那是 HAL/用户态。\n' | tee -a "$out"
fi
printf 'written=%s\n' "$out"
