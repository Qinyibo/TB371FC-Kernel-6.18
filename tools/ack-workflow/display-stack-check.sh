#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== downstream display stack present? ==="
for t in "$OUR" "$ACK"; do
  echo "--- $(basename "$(dirname "$t")") ---"
  ls -d "$t/techpack/display" 2>/dev/null && echo "  techpack/display: YES" || echo "  techpack/display: no"
  ls -d "$t/drivers/gpu/drm/msm" 2>/dev/null >/dev/null && echo "  drm/msm: YES" || echo "  drm/msm: no"
  ls "$t/drivers/gpu/drm/msm/" 2>/dev/null | head -6
  echo -n "  downstream sde files: "; ls "$t/drivers/gpu/drm/msm/" 2>/dev/null | grep -c '^sde_\|^dsi_' || true
  echo -n "  adreno dir: "; ls -d "$t/drivers/gpu/drm/msm/adreno" 2>/dev/null || echo none
done
echo
echo "=== does our DTB use downstream compatible? ==="
DTB=/var/tmp/verify-090/rd/payload/board.dtb
fdtget -t s "$DTB" /soc@0/display-subsystem@ae00000 compatible 2>/dev/null
fdtget -t s "$DTB" /soc@0/gpu@3d00000 compatible 2>/dev/null
echo
echo "=== ACK source: mdss_mdp / sde_kms symbols? ==="
grep -rl 'mdss_mdp' "$ACK/drivers/gpu/drm/msm" 2>/dev/null | head -3 || echo "(none)"
grep -rl 'sde_kms_hw_init' "$ACK/drivers/gpu/drm" 2>/dev/null | head -3 || echo "(none)"
