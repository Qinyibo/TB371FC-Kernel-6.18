#!/usr/bin/env bash
set -u
DTB=/var/tmp/tb371fc-los23-local-20261128/local-test-106-embeddedfw/payload/board.dtb
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a

echo "=== 1. which reserved-memory region contains 0x9ce80700 ==="
python3 - "$DTB" <<'PY'
import subprocess, sys
dtb = sys.argv[1]
def cells(node, prop):
    try:
        out = subprocess.check_output(["fdtget","-t","x",dtb,node,prop], text=True).split()
        return [int(x,16) for x in out]
    except subprocess.CalledProcessError:
        return []
try:
    nodes = subprocess.check_output(["fdtget","-l",dtb,"/reserved-memory"], text=True).split()
except subprocess.CalledProcessError:
    nodes = []
target = 0x9ce80700
print(f"target {target:#x}")
for n in nodes:
    path = f"/reserved-memory/{n}"
    reg = cells(path, "reg")
    if len(reg) < 4:
        continue
    addr = (reg[0] << 32) | reg[1]
    size = (reg[2] << 32) | reg[3]
    mark = "  <== contains target" if addr <= target < addr + size else ""
    print(f"{n:34s} {addr:#012x} .. {addr+size:#012x}  size={size:#x}{mark}")
PY

echo
echo "=== 2. where the display IOMMU domain is created / used (ACK) ==="
grep -rn 'msm_gem_smmu_domain_create\|mdp_unsec\|mdp_sec\|MSM_IOMMU_DOMAIN' \
     "$ACK/drivers/gpu/drm/msm/" | head -20

echo
echo "=== 3. iommu mapping helpers used by the display ==="
grep -rn 'iommu_map_sgtable\|msm_gem_kms_vma\|msm_gem_vma' "$ACK/drivers/gpu/drm/msm/msm_gem_vma.c" "$ACK/drivers/gpu/drm/msm/msm_gem.c" 2>/dev/null | head -12
