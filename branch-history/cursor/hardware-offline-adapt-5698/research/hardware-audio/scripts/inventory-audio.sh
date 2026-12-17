#!/usr/bin/env bash
# 只读清点。不放音，不写功放寄存器，不 bind 驱动。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN audio-inventory\n'
	exit 0
fi

if [[ ! -r /proc/cmdline ]]; then
	printf 'NOT_ON_DEVICE\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-audio-inventory.txt}
mkdir -p "$(dirname "$out")"
{
	printf 'uname=%s\n' "$(uname -r)"
	printf 'snd_dev:\n'
	ls -l /dev/snd 2>/dev/null || printf 'NO_/dev/snd\n'
	printf 'sound_cards:\n'
	cat /proc/asound/cards 2>/dev/null || true
	printf 'modules:\n'
	lsmod 2>/dev/null | awk '$1 ~ /snd|wsa|wcd|tfa|q6/ {print}' || true
	if command -v dumpsys >/dev/null 2>&1; then
		printf 'audio_services:\n'
		service list 2>/dev/null | grep -E 'audio|Audio' || true
		printf 'audio_flinger_policy:\n'
		dumpsys media.audio_policy 2>/dev/null | head -n 40 || true
	fi
	printf 'hal_maps:\n'
	for pid in $(pidof android.hardware.audio.service android.hardware.audio@7.0-service android.hardware.audio@6.0-service 2>/dev/null || true); do
		printf 'pid=%s\n' "$pid"
		tr '\0' '\n' < "/proc/$pid/cmdline" || true
		printf '\n'
		grep -E 'audio\.primary|audio\.stub' "/proc/$pid/maps" || true
	done
} >"$out"
printf 'written=%s\n' "$out"
