#!/usr/bin/env bash
set -euo pipefail
src=$(dirname "$(realpath "$0")")
export base_sha=735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c
export binary_sha=ef0217388e096c4b810033be16a3b69e0ac257bbf891bb96bceadf816f07027e
exec bash "$src/../tools/pack-aidl.sh" "$src" usb "$@"
