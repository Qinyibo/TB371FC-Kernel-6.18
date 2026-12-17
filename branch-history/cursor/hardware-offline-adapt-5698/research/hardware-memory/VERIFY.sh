#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
bash -n "$root/BUILD.sh" "$root/scripts/audit-readonly.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/audit-readonly.sh"
python3 -m py_compile "$root/scripts/mem_cap_math.py"
TB371FC_HOST_DRY=1 bash "$root/scripts/audit-readonly.sh"
bash "$root/BUILD.sh"
if grep -R -n -E 'mem=8192M|mem=8G' "$root/PATCHSET" "$root/scripts"; then
	printf '候选里出现了全内存参数\n' >&2
	exit 4
fi
printf 'MEMORY_VERIFY_STATIC_OK\n'
