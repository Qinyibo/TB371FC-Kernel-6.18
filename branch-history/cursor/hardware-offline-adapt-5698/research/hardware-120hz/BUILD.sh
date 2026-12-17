#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
python3 "$root/scripts/refresh_math.py"

if [[ -n "${ACK_SRC:-}" ]]; then
	panel=$ACK_SRC/drivers/gpu/drm/panel/panel-novatek-nt36523.c
	if [[ ! -f "$panel" ]]; then
		printf 'ACK 树里没有 %s\n' "$panel" >&2
		exit 3
	fi
	if ! grep -q 'vsync_start = 3916' "$panel"; then
		printf '面板源码不是 test-123 的 60Hz VFP（没有 vsync_start = 3916）。停止，不要手改别的时序。\n' >&2
		exit 4
	fi
	printf 'ACK 面板仍是 60Hz VFP。本脚本不编译。用 ACK 的模块编译只重编 panel-novatek-nt36523.ko。\n'
else
	printf '未设置 ACK_SRC：只做算术和补丁夹具。不是编译通过。\n'
fi
printf 'HZ_BUILD_STATIC_OK\n'
