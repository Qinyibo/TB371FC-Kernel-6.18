#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 3 ]]; then echo "Usage: $0 FACTORY_ROOT WORK_DIR MKBOOTIMG_DIR" >&2; exit 2; fi
root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
factory=$(cd -- "$1" && pwd)
work=$(mkdir -p -- "$2" && cd -- "$2" && pwd)
mkbootimg=$(cd -- "$3" && pwd)
MKBOOTIMG="$mkbootimg" "$root/scripts/preview/extract-factory-resources.sh" "$factory" "$work"
"$root/scripts/preview/audit-vendor-pack.sh" "$work/vendor-pack" "$work/audit"
(cd "$work" && sha256sum -c resource.sha256)
printf 'Bottom-layer resources prepared at %s\n' "$work"
