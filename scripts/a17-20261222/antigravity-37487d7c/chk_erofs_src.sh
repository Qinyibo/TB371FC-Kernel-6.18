#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== mmu_gather_batch struct ==="
grep -n -A 12 "struct mmu_gather_batch" "$S/include/asm-generic/tlb.h" | head -n 20
echo "=== z_erofs_lz4_decompress_mem ==="
grep -n -A 55 "static int z_erofs_lz4_decompress_mem" "$S/fs/erofs/decompressor.c" | head -n 60
echo "=== erofs_read_inode bogus i_mode ==="
grep -n -B 10 -A 12 "bogus i_mode" "$S/fs/erofs/inode.c" | head -n 30
echo "=== sm8250 qcom_smmu_500_impl0_data ==="
grep -n -B 2 -A 15 "qcom_smmu_500_impl0_data" "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" | head -n 25
echo "=== ufs-qcom.c sm8250_of_match ==="
grep -n -B 3 -A 12 "sm8250" "$S/drivers/ufs/host/ufs-qcom.c" | head -n 25
echo "=== qcom_scm / arm64 cache / tlbi ==="
grep -n -A 12 "Broken broadcast TLBI" "$S/arch/arm64/kernel/cpufeature.c" | head -n 20
echo "=== w07 dpu_kms patch & sde54 check ==="
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07-build/dpu-kms-w07-clean.patch | head -n 60