#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 3 ]]; then
    echo "Usage: $0 OUTPUT_DIR CLANG_BIN FIRMWARE_DIR" >&2
    exit 2
fi

root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
"$root/scripts/preview/build-kernel.sh" "$1/kernel" "$2" "$3"
printf 'Bottom-layer kernel build completed at %s\n' "$1/kernel"
