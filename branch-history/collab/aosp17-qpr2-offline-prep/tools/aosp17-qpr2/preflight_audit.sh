#!/usr/bin/env bash
# Offline preflight audit before migrating TB371FC (Linux 6.18.65) to AOSP 17 QPR2 (SDK 37.2).
# Read-only script: never modifies source trees.
set -euo pipefail

DEVICE_TREE="${1:-}"
KERNEL_CONFIG="${2:-}"

echo "=== TB371FC AOSP 17 QPR2 Offline Preflight Audit ==="
echo "Timestamp (UTC): $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo ""

echo "[1/6] Host environment & disk check"
if command -v python3 >/dev/null 2>&1; then
  PY_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
  echo "  python3: ${PY_VER} (Android 17 QPR2 CTS-V/host tests require >= 3.12)"
else
  echo "  WARN: python3 not found"
fi
df -h . | awk 'NR==1 || NR==2 {print "  " $0}'
echo "  (Recommended free space for AOSP 17 QPR2 source + out: >= 550G)"
echo ""

if [[ -n "${DEVICE_TREE}" && -d "${DEVICE_TREE}" ]]; then
  echo "[2/6] ueventd.rc path check in ${DEVICE_TREE}"
  grep -rn "ueventd" "${DEVICE_TREE}" --include="*.mk" --include="*.bp" 2>/dev/null | head -n 25 || true
  echo "  -> Verify ueventd rules install to /vendor/etc/ueventd.rc (NOT /vendor/ueventd.rc)"
  echo ""

  echo "[3/6] Deprecated Android 17 / QPR2 properties & APIs"
  grep -rnE "supports_background_blur|setProcessImportant|getLockoutAttemptDeadline" "${DEVICE_TREE}" 2>/dev/null | head -n 25 || echo "  OK: none found"
  echo ""

  echo "[4/6] Legacy /dev/ion & HIDL (lights/dumpstate/power.stats) references"
  grep -rnE "/dev/ion|ion_device|android\.hardware\.light@|android\.hardware\.dumpstate@|android\.hardware\.power\.stats@|IMapper" "${DEVICE_TREE}" 2>/dev/null | head -n 30 || echo "  OK: none found"
  echo ""

  echo "[5/6] Vendor API / FCM level & fstab wrappedkey check"
  grep -rnE "ro\.vendor\.api_level|BOARD_SHIPPING_API_LEVEL|PRODUCT_SHIPPING_API_LEVEL|target-level|wrappedkey" "${DEVICE_TREE}" 2>/dev/null | head -n 25 || echo "  INFO: no explicit entries found"
  echo ""
else
  echo "[2-5/6] Skipped device tree scan (pass DEVICE_TREE path as arg 1)"
  echo ""
fi

echo "[6/6] Linux 6.18.65 kernel config check"
if [[ -n "${KERNEL_CONFIG}" && -f "${KERNEL_CONFIG}" ]]; then
  for opt in \
    CONFIG_EROFS_FS \
    CONFIG_MEMCG \
    CONFIG_CGROUP_FREEZER \
    CONFIG_CACHED_APPS_FREEZER \
    CONFIG_DEBUG_INFO_BTF \
    CONFIG_BPF_SYSCALL \
    CONFIG_DM_DEFAULT_KEY \
    CONFIG_ZRAM_WRITEBACK \
    CONFIG_ZRAM_ANDROID_IOCTL; do
    match="$(grep -E "^(${opt}=|# ${opt} is not set)" "${KERNEL_CONFIG}" || true)"
    if [[ -n "${match}" ]]; then
      echo "  ${match}"
    else
      echo "  MISSING: ${opt}"
    fi
  done
else
  echo "  Skipped kernel config check (pass .config/defconfig path as arg 2)"
fi

echo ""
echo "=== Preflight Audit Complete ==="
