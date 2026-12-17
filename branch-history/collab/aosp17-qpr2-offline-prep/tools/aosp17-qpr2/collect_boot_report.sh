#!/usr/bin/env bash
# Collect a compact (<=200 lines) AOSP 17 QPR2 boot/peripheral diagnostic report for AI handoff.
set -euo pipefail

OUT_DIR="${1:-tools/aosp17-qpr2/reports}"
mkdir -p "${OUT_DIR}"
TS="$(date -u '+%Y%m%d-%H%M%S')"
OUT_FILE="${OUT_DIR}/boot-report-${TS}.txt"

if ! command -v adb >/dev/null 2>&1; then
  echo "ERROR: adb not found in PATH" >&2
  exit 1
fi

adb wait-for-device

{
  echo "=== TB371FC AOSP 17 QPR2 Compact Boot Report (${TS} UTC) ==="
  echo ""
  echo "## [1] System & Kernel Identity"
  adb shell '
    echo "kernel=$(uname -r)"
    echo "sdk=$(getprop ro.build.version.sdk) release=$(getprop ro.build.version.release) spl=$(getprop ro.build.version.security_patch)"
    echo "vendor_api=$(getprop ro.vendor.api_level) selinux=$(getenforce) slot=$(getprop ro.boot.slot_suffix)"
    echo "memfd_class=$(cat /sys/fs/selinux/policy_capabilities/memfd_class 2>/dev/null || echo N/A)"
    echo "zram_backing=$(cat /sys/block/zram0/backing_dev 2>/dev/null || echo N/A)"
  '

  echo ""
  echo "## [2] Fatal / Abort / Tombstone Lines (max 35)"
  adb logcat -d -b all 2>/dev/null \
    | grep -E "FATAL EXCEPTION|Abort message:|gralloc-mapper|bpfloader-failed|enablefilecrypto_failed|ueventd.*denied|VINTF|check_vintf" \
    | tail -n 35 || true

  echo ""
  echo "## [3] Deduplicated SELinux AVC Denials (max 50)"
  adb logcat -d -b all 2>/dev/null \
    | grep "avc:  denied" \
    | sed -E 's/^.*avc:  denied/avc: denied/; s/pid=[0-9]+ //g; s/ino=[0-9]+ //g' \
    | sort -u \
    | head -n 50 || true

  echo ""
  echo "## [4] Display / HWC / Camera / Audio / mmd Errors (max 45)"
  adb logcat -d -b main -b system 2>/dev/null \
    | grep -iE "(SurfaceFlinger|hwcomposer|drmhwc|CameraService|camera-af-torch|mmd|CachedAppOptimizer|AudioFlinger).*(E |F |error|fail|timeout|SKIPPED_)" \
    | tail -n 45 || true

  echo ""
  echo "## [5] Kernel dmesg Errors (max 30)"
  adb shell 'dmesg -l err,crit,alert,emerg 2>/dev/null | tail -n 30' || true
} | head -n 200 > "${OUT_FILE}"

echo "Saved compact report ($(wc -l < "${OUT_FILE}") lines): ${OUT_FILE}"
