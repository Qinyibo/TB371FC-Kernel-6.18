#!/usr/bin/env bash
# 读 DRM 模式和 SurfaceFlinger 刷新率。不写设置，不发 DCS。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN measure-refresh\n'
	exit 0
fi

if [[ ! -d /sys/class/drm ]]; then
	printf 'NOT_ON_DEVICE no /sys/class/drm\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-refresh.txt}
{
	printf 'uname=%s\n' "$(uname -r)"
	printf 'cmdline_mem=%s\n' "$(tr ' ' '\n' < /proc/cmdline | grep '^mem=' || true)"
	for modes in /sys/class/drm/card*-DSI-*/modes /sys/class/drm/card*-DSI-*/status; do
		if [[ -e "$modes" ]]; then
			printf 'FILE %s\n' "$modes"
			cat "$modes"
		fi
	done
	if command -v dumpsys >/dev/null 2>&1; then
		dumpsys display 2>/dev/null | grep -E 'DisplayMode|refreshRate|fps|1840|2944' | head -n 80 || true
		dumpsys SurfaceFlinger 2>/dev/null | grep -E 'refresh|fps|1840|2944' | head -n 40 || true
	fi
} >"$out"
printf 'written=%s\n' "$out"
printf 'FAIL if this file is the only proof: settings properties are not acceptance.\n'
