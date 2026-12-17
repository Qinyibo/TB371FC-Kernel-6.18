#!/usr/bin/env bash
# 从 1% 音量试播。拒绝高增益。不关温控，不写保护寄存器。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN play-low-volume\n'
	exit 0
fi

percent=${1:-1}
case "$percent" in
	''|*[!0-9]*)
		printf '音量必须是整数百分比\n' >&2
		exit 2
		;;
esac

if [[ "$percent" -lt 1 ]]; then
	percent=1
fi

if [[ "$percent" -gt 5 && "${TB371FC_AUDIO_VOLUME_ACK:-}" != "1" ]]; then
	printf '拒绝：默认不超过 5%%。确认保护仍在之后才允许 TB371FC_AUDIO_VOLUME_ACK=1，且仍不超过 15。\n' >&2
	exit 3
fi

if [[ "$percent" -gt 15 ]]; then
	printf '拒绝：本脚本不允许超过 15%%。\n' >&2
	exit 3
fi

if [[ ! -d /dev/snd ]]; then
	printf '没有 /dev/snd。先跑 inventory。不要用 Audio HAL stub 假装已经出声。\n' >&2
	exit 4
fi

if ! command -v speaker-test >/dev/null 2>&1; then
	printf '没有 speaker-test。不要改用更大的播放器碰运气。\n' >&2
	exit 5
fi

# 0.01–0.15。speaker-test 的 -l 是循环次数，音量用环境变量约定由调用者先把 ALSA
# 控件设好。这里不调用 amixer 去关 limit/protection 控件。
printf 'PLAN percent=%s\n' "$percent"
printf '在放音前用 alsactl 或 tinymix 只降低 PCM/Master。看到名字里带 protect、limit、temp 的控件时不要写它。\n'
if [[ "${TB371FC_AUDIO_PLAY:-}" != "1" ]]; then
	printf '干跑。真正出声需要 TB371FC_AUDIO_PLAY=1，并且人在机器旁边。\n'
	exit 0
fi

duration=${TB371FC_AUDIO_SECONDS:-2}
if [[ "$duration" -gt 5 ]]; then
	duration=5
fi
speaker-test -c 2 -t sine -f 440 -l 1 -p "$duration" || {
	printf 'speaker-test 失败。不要提高增益重试。\n' >&2
	exit 6
}
printf 'PLAY_DONE percent=%s seconds=%s\n' "$percent" "$duration"
