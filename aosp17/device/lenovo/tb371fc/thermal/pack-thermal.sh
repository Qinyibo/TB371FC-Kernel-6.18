#!/usr/bin/env bash
set -euo pipefail
src=$(dirname "$(realpath "$0")")
export base_sha=4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573
export binary_sha=937d8f5ac3c9c58474acab56fc745f838decc7d10a7f32f4942722438e1ddfc7
exec bash "$src/../tools/pack-aidl.sh" "$src" thermal "$@"
