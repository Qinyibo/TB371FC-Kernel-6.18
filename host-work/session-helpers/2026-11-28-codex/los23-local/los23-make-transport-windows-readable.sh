#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
for name in system.raw system.gz data.raw data.gz; do
    target=$base/soft-security-1/transport/$name
    if [ -L "$target" ]; then
        ln -Tf "$base/transport/$name" "$target"
    elif [ ! "$target" -ef "$base/transport/$name" ]; then
        printf 'Unexpected file at %s\n' "$target" >&2
        exit 1
    fi
done
