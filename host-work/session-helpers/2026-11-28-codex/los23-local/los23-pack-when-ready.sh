#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
helper_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
deadline=$((SECONDS + 1800))
while [ ! -s "$base/kernel.sha256" ] || [ ! -s "$base/transport/transport.sizes" ]; do
    if (( SECONDS >= deadline )); then
        printf 'Timed out awaiting verified Android kernel and transport inputs\n' >&2
        exit 1
    fi
    sleep 5
done
bash "$helper_dir/los23-pack-local.sh" "${1:-local-test-009}" pack

