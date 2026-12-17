#!/usr/bin/env bash
# Read-only snapshot for comparing TB371FC vendor images across boots.
# Usage: ADB=/path/to/adb bash collect-boot-baseline.sh
set -euo pipefail
"${ADB:-adb}" -d shell sh -s <<'DEVICE'
set -eu
hardware="$(getprop ro.boot.hardware)"
if [ "$hardware" != tb371fc ]; then
    printf 'Unexpected hardware: %s\n' "$hardware" >&2
    exit 1
fi

prop() { printf '%s=%s\n' "$1" "$(getprop "$2")"; }
link() {
    target="$(readlink -f "$2" 2>/dev/null || true)"
    if [ -z "$target" ] || [ ! -b "$target" ]; then target=unavailable; fi
    printf '%s=%s\n' "$1" "$target"
}

prop hardware ro.boot.hardware
prop slot ro.boot.slot_suffix
printf 'kernel=%s\n' "$(uname -r)"
printf 'selinux=%s\n' "$(getenforce)"
prop boot_completed sys.boot_completed
prop qsee_listeners vendor.sys.listeners.registered
prop gatekeeper init.svc.vendor.gatekeeper-1-0
prop fingerprint_hal init.svc.vendor.fps_hal

boot=/dev/block/bootdevice
ufs=/dev/block/platform/soc@0/1d84000.ufshc
printf 'bootdevice_link=%s\n' "$(readlink "$boot" 2>/dev/null || printf 'not-a-symlink')"
framework_frp="$(getprop ro.frp.pst)"
printf 'framework_frp_property=%s\n' "${framework_frp:-unset}"
link framework_frp "$framework_frp"
link active_frp "$boot/by-name/frp"
link direct_ufs_frp "$ufs/by-name/frp"
link active_ssd "$boot/by-name/ssd"
link direct_ufs_ssd "$ufs/by-name/ssd"

# Only emit aggregate state, never raw dumpsys output or fingerprint IDs.
fp="$(dumpsys -t 3 fingerprint 2>/dev/null || true)"
count="$(printf '%s\n' "$fp" | grep -oE '"count":[0-9]+' | head -n 1 | cut -d: -f2)"
deaths="$(printf '%s\n' "$fp" | sed -n 's/.*HAL deaths since last reboot: \([0-9][0-9]*\).*/\1/p' | head -n 1)"
queue=unknown
if printf '%s\n' "$fp" | grep -q 'Current operation: null'; then
    queue=idle
elif printf '%s\n' "$fp" | grep -q 'Current operation:'; then
    queue=busy
fi
printf 'framework_enrolled_first_entry=%s\nhal_deaths=%s\nfingerprint_queue=%s\n' "${count:-unknown}" "${deaths:-unknown}" "$queue"
# This is not a HAL enumerate() call and never tests credentials.
DEVICE
