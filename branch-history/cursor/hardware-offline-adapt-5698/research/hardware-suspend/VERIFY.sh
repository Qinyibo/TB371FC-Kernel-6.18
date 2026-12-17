#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
bash -n "$root/BUILD.sh" "$root/scripts/sleep-stage.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/sleep-stage.sh"
python3 -m py_compile "$root/scripts/cmdline_matrix.py"
TB371FC_HOST_DRY=1 bash "$root/scripts/sleep-stage.sh"
bash "$root/BUILD.sh"
printf 'SUSPEND_VERIFY_STATIC_OK\n'
