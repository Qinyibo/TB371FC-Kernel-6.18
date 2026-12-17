#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: $0 RESOURCE_DIR MANIFEST" >&2
    exit 2
fi

resource_dir=$(cd -- "$1" && pwd)
manifest=$(cd -- "$(dirname -- "$2")" && pwd)/$(basename -- "$2")

if [[ ! -f "$manifest" ]]; then
    echo "Manifest not found: $manifest" >&2
    exit 1
fi

# Older restricted resource bundles may carry the manifest's own digest. It is
# metadata for the bundle and cannot be verified before the bundle is read.
(cd -- "$resource_dir" && awk '$2 != "./resource.sha256" && $2 != "resource.sha256"' "$manifest" | sha256sum -c -)
