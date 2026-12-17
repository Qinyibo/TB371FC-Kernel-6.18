#!/usr/bin/env bash
# 只读。不写物理页，不改 mem=。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN memory-audit\n'
	exit 0
fi

if [[ ! -r /proc/cmdline ]]; then
	printf 'NOT_ON_DEVICE\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-mem-audit.txt}
mkdir -p "$(dirname "$out")"
{
	printf 'uname=%s\n' "$(uname -r)"
	printf 'mem_token=%s\n' "$(tr ' ' '\n' < /proc/cmdline | grep '^mem=' || true)"
	grep -E '^(MemTotal|MemFree|MemAvailable):' /proc/meminfo
	printf 'highest_system_ram:\n'
	awk '/System RAM/ {print}' /proc/iomem | tail -n 5
} >"$out"

token=$(tr ' ' '\n' < /proc/cmdline | grep '^mem=' || true)
if [[ "$token" != "mem=4608M" ]]; then
	printf 'class=NOT_SUCCESS_CAP token=%s\n' "$token" | tee -a "$out" >&2
	printf 'note=不要在这份启动上做扩容试验。\n' | tee -a "$out" >&2
	exit 3
fi
printf 'class=SUCCESS_CAP_READONLY\n' | tee -a "$out"
printf 'written=%s\n' "$out"
