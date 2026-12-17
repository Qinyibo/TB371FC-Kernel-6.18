#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
bash -n "$root/BUILD.sh" "$root/scripts/classify-bt.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/classify-bt.sh"
TB371FC_HOST_DRY=1 bash "$root/scripts/classify-bt.sh"
bash "$root/BUILD.sh"
if grep -R -n 'status = "okay"' "$root/PATCHSET"; then
	printf '禁用事实节点被改成 okay\n' >&2
	exit 5
fi
printf 'BT_VERIFY_STATIC_OK\n'
