#!/usr/bin/env bash
# 只读分类。不 modprobe，不写 sysfs，不改 mem=，不碰固件文件内容。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN wifi-classifier\n'
	exit 0
fi

if [[ ! -r /proc/cmdline ]]; then
	printf 'NOT_ON_DEVICE missing /proc/cmdline\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-wifi-class.txt}
mkdir -p "$(dirname "$out")"

class=UNKNOWN
note=""

pci_count=0
if [[ -d /sys/bus/pci/devices ]]; then
	pci_count=$(find /sys/bus/pci/devices -mindepth 1 -maxdepth 1 -type l 2>/dev/null | wc -l | tr -d ' ')
fi

qca_path=""
for dev in /sys/bus/pci/devices/*; do
	[[ -e "$dev/vendor" ]] || continue
	vendor=$(cat "$dev/vendor")
	device=$(cat "$dev/device")
	if [[ "$vendor" == "0x17cb" && "$device" == "0x1101" ]]; then
		qca_path=$dev
		break
	fi
done

driver=""
if [[ -n "$qca_path" && -L "$qca_path/driver" ]]; then
	driver=$(basename "$(readlink "$qca_path/driver")")
fi

wlan=0
if [[ -d /sys/class/net/wlan0 ]]; then
	wlan=1
fi

{
	printf 'cmdline_mem=%s\n' "$(tr ' ' '\n' < /proc/cmdline | grep -E '^mem=' || true)"
	printf 'pci_devices=%s\n' "$pci_count"
	printf 'qca6390_sysfs=%s\n' "${qca_path:-none}"
	printf 'qca6390_driver=%s\n' "${driver:-none}"
	printf 'wlan0=%s\n' "$wlan"
	printf 'lsmod_ath11k=%s\n' "$(lsmod 2>/dev/null | awk '$1 ~ /ath11k|mhi|qrtr/ {print $1}' | tr '\n' ' ')"
	if [[ -d /sys/class/net/wlan0/phy80211 ]]; then
		printf 'phy80211=present\n'
	else
		printf 'phy80211=absent\n'
	fi
	printf 'firmware_board2=%s\n' "$(ls /lib/firmware/ath11k/QCA6390/hw2.0/board-2.bin /vendor/firmware/ath11k/QCA6390/hw2.0/board-2.bin 2>/dev/null || true)"
	printf 'dmesg_ath11k_tail:\n'
	dmesg 2>/dev/null | grep -E 'ath11k|qca6390|mhi |qrtr' | tail -n 40 || true
} >"$out"

if [[ -z "$qca_path" ]]; then
	class=A
	note="PCIe 上没有 17cb:1101。先看 DTB 是否启用 pcie0，不要先改 Android Wi-Fi 设置。"
elif [[ -z "$driver" ]]; then
	class=B
	note="设备已枚举但没有驱动绑定。检查 ath11k_pci.ko 是否在镜像里以及 vermagic。"
elif dmesg 2>/dev/null | grep -E 'ath11k.*fail|failed to load|board.?2' | grep -q .; then
	class=C
	note="驱动已绑定，日志里有固件或 board 文件失败。核对 board-2.bin 键 bus=pci,qmi-chip-id=0,qmi-board-id=255。"
elif [[ "$wlan" -eq 0 ]]; then
	class=D
	note="固件路径需再看 dmesg。当前没有 wlan0。"
else
	class=E
	note="wlan0 已存在。用 iw 扫描区分 E/F/G。设置里开关打不开不能单独当成内核故障。"
fi

# 细化 E/F/G：只有 wlan0 且调用方显式允许调用 iw 时才扫描。默认不扫描。
if [[ "$class" == "E" && "${TB371FC_WIFI_IW_SCAN:-}" == "1" ]] && command -v iw >/dev/null 2>&1; then
	if iw dev wlan0 scan >/tmp/tb371fc-iw-scan.txt 2>/tmp/tb371fc-iw-scan.err; then
		bss=$(grep -c '^BSS ' /tmp/tb371fc-iw-scan.txt || true)
		printf 'iw_scan_bss=%s\n' "$bss" >>"$out"
		if [[ "$bss" -eq 0 ]]; then
			class=E
			note="iw 扫描退出 0 但 BSS=0。仍属内核/固件/监管，不是 HAL。"
		else
			class=E
			note="Linux iw 扫描到 ${bss} 个 BSS。若设置仍不可用，类 E：HAL/wpa_supplicant/wificond。"
		fi
	else
		class=E
		note="wlan0 在，但 iw scan 失败。看 /tmp/tb371fc-iw-scan.err。"
	fi
fi

printf 'class=%s\n' "$class" | tee -a "$out"
printf 'note=%s\n' "$note" | tee -a "$out"
printf 'written=%s\n' "$out"
