#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: $0 WORK_DIR" >&2
    exit 2
fi

work=$(cd -- "$1" && pwd)
test -x "$work/toolchain/linux-x86/clang-r596125/bin/clang"
test -f "$work/tools/mkbootimg/mkbootimg.py"
test -f "$work/tools/mkbootimg/unpack_bootimg.py"
test -f "$work/public-tools.lock"

clang_version=$("$work/toolchain/linux-x86/clang-r596125/bin/clang" --version | head -1)
printf 'clang: %s\n' "$clang_version"
printf 'mkbootimg: %s\n' "$(git -C "$work/tools/mkbootimg" rev-parse HEAD 2>/dev/null || echo archive)"
printf 'public tool checks: OK\n'
