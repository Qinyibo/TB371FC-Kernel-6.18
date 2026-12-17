#!/usr/bin/env bash
# Firmware program hashes only. Never touches biometric or credential storage.
set -euo pipefail
"${ADB:-adb}" -d shell sh -s <<'DEVICE'
set -eu
[ "$(getprop ro.boot.hardware)" = tb371fc ] || { echo hardware_not_tb371fc; exit 3; }
slot="$(getprop ro.boot.slot_suffix)"
case "$slot" in _a|_b) ;; *) echo unknown_active_slot; exit 3 ;; esac
printf 'slot=%s\n' "$slot"
metadata="$(awk '$2=="/vendor/firmware_mnt" {print $1,$3,$4; exit}' /proc/mounts)"
set -- $metadata
if [ "$#" -eq 3 ]; then
    byname="$(readlink -f "/dev/block/by-name/modem$slot" 2>/dev/null || true)"
    mounted="$(readlink -f "$1" 2>/dev/null || true)"
    if [ -n "$byname" ] && [ "$byname" = "$mounted" ]; then
        echo firmware_source=active_slot_modem
    else
        echo firmware_source=not_confirmed
    fi
    case ",$3," in *,ro,*) echo firmware_mount=read_only ;; *) echo firmware_mount=not_read_only ;; esac
    printf 'firmware_filesystem=%s\n' "$2"
else
    echo firmware_mount=not_found
fi
for base in /vendor/firmware_mnt/image /vendor/firmware /odm/firmware; do
    n=0
    for f in "$base"/goodixfp.mdt "$base"/goodixfp.b[0-9][0-9]; do
        [ -f "$f" ] || continue
        [ "$n" -gt 0 ] || printf 'firmware_directory=%s\n' "$base"
        h="$(sha256sum "$f")"
        size="$(stat -Lc '%s' "$f")"
        n=$((n+1))
        printf '%s %s %s\n' "${f##*/}" "$size" "${h%% *}"
    done
    printf 'files_found=%s path=%s\n' "$n" "$base"
done
DEVICE
