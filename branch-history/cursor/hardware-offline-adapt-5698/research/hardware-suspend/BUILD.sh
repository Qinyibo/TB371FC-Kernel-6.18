#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
python3 -m py_compile "$root/scripts/cmdline_matrix.py"
sample="console=ttyGS0 mem=4608M qcom_wdt.arm_at_probe=1 cpuidle.off=1 cpufreq.off=1 nohz=off clk_ignore_unused"
out=$(python3 "$root/scripts/cmdline_matrix.py" "$sample")
printf '%s\n' "$out" | grep -q 'remove=cpuidle.off=1'
printf '%s\n' "$out" | grep -q 'mem=4608M'
# 下一条 cmdline 不得再含被删除的标记。
next=$(printf '%s\n' "$out" | sed -n 's/^cmdline=//p')
case " $next " in
	*" cpuidle.off=1 "*) printf '矩阵没有删掉 cpuidle\n' >&2; exit 4 ;;
esac
case " $next " in
	*" cpufreq.off=1 "*) ;;
	*) printf '矩阵多删了 cpufreq\n' >&2; exit 4 ;;
esac
if python3 "$root/scripts/cmdline_matrix.py" "console=ttyGS0 qcom_wdt.arm_at_probe=1 cpuidle.off=1"; then
	printf '缺 mem= 时必须拒绝\n' >&2
	exit 5
fi
printf 'SUSPEND_BUILD_STATIC_OK\n'
