#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
bash -n "$root/BUILD.sh" "$root/scripts/inventory-audio.sh" "$root/scripts/play-low-volume.sh"
shellcheck "$root/BUILD.sh" "$root/scripts/inventory-audio.sh" "$root/scripts/play-low-volume.sh"
TB371FC_HOST_DRY=1 bash "$root/scripts/inventory-audio.sh"
TB371FC_HOST_DRY=1 bash "$root/scripts/play-low-volume.sh"
if bash "$root/scripts/play-low-volume.sh" 40; then
	printf '高音量竟然被接受\n' >&2
	exit 6
fi
bash "$root/BUILD.sh"
printf 'AUDIO_VERIFY_STATIC_OK\n'
