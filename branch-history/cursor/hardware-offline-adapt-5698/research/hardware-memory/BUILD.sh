#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
python3 "$root/scripts/mem_cap_math.py"
printf 'MEMORY_BUILD_STATIC_OK\n'
