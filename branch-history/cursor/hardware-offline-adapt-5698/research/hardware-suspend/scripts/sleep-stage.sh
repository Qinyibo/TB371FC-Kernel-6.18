#!/usr/bin/env bash
# 分级休眠。默认不写 /sys/power/state。
set -euo pipefail

if [[ "${TB371FC_HOST_DRY:-}" == "1" ]]; then
	printf 'HOST_DRY_RUN sleep-stage\n'
	exit 0
fi

if [[ ! -r /proc/cmdline ]]; then
	printf 'NOT_ON_DEVICE\n' >&2
	exit 2
fi

out=${1:-/data/local/tmp/tb371fc-sleep.txt}
mkdir -p "$(dirname "$out")"
cmd=$(tr '\n' ' ' < /proc/cmdline)

{
	printf 'cmdline=%s\n' "$cmd"
	printf 'mem_token=%s\n' "$(tr ' ' '\n' < /proc/cmdline | grep '^mem=' || true)"
	printf 'power_state=%s\n' "$(cat /sys/power/state 2>/dev/null || true)"
	printf 'mem_sleep=%s\n' "$(cat /sys/power/mem_sleep 2>/dev/null || true)"
	if [[ -e /sys/class/watchdog/watchdog0/state ]]; then
		printf 'watchdog_state=%s\n' "$(cat /sys/class/watchdog/watchdog0/state)"
		printf 'watchdog_timeout=%s\n' "$(cat /sys/class/watchdog/watchdog0/timeout 2>/dev/null || true)"
	else
		printf 'watchdog_sysfs=absent\n'
	fi
	for drm in /sys/class/drm/card*-DSI-*/dpms /sys/class/drm/card*-DSI-*/enabled; do
		if [[ -f "$drm" ]]; then
			printf '%s=%s\n' "$drm" "$(cat "$drm")"
		fi
	done
} >"$out"

if ! tr ' ' '\n' < /proc/cmdline | grep -qx 'mem=4608M'; then
	printf '拒绝：cmdline 没有 mem=4608M\n' | tee -a "$out" >&2
	exit 3
fi

if tr ' ' '\n' < /proc/cmdline | grep -qx 'cpuidle.off=1'; then
	printf 'class=BLOCKED_CPUIDLE_OFF\n' | tee -a "$out"
	printf 'note=下一次开机只删 cpuidle.off=1。这次不要 echo freeze。\n' | tee -a "$out"
	exit 0
fi

if [[ "${TB371FC_ALLOW_S2IDLE:-}" != "1" ]]; then
	printf 'class=INVENTORY_ONLY\n' | tee -a "$out"
	printf 'note=未允许 s2idle。息屏请用电源键，本脚本不写电源状态。\n' | tee -a "$out"
	exit 0
fi

if [[ ! -e /sys/class/rtc/rtc0/wakealarm ]]; then
	printf 'class=NO_RTC_WAKE\n' | tee -a "$out"
	printf 'note=没有 rtc 唤醒闹钟，拒绝进入 freeze。\n' | tee -a "$out" >&2
	exit 4
fi

if [[ ! -e /sys/class/watchdog/watchdog0/state ]]; then
	printf 'class=NO_WATCHDOG_SYSFS\n' | tee -a "$out"
	exit 4
fi

# 15 秒后由 RTC 唤醒。不改看门狗超时，不写 mem_sleep。
echo '+15' > /sys/class/rtc/rtc0/wakealarm
printf 'class=ENTER_FREEZE\n' | tee -a "$out"
echo freeze > /sys/power/state
printf 'class=RESUMED\n' | tee -a "$out"
