#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
for line in hardware-wifi hardware-bluetooth hardware-audio hardware-suspend hardware-120hz hardware-memory; do
	printf '== %s ==\n' "$line"
	bash "$root/$line/VERIFY.sh"
done
printf 'ALL_RESEARCH_STATIC_OK\n'
