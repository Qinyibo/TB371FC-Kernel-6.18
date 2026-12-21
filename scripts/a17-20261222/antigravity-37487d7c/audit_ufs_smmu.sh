#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== ufs-qcom.c caps/quirks/init (lines 1240-1370) ==="
sed -n '1240,1370p' "$S/drivers/ufs/host/ufs-qcom.c"
echo "=== ufs-qcom.c of_match & dma mask ==="
grep -n -C 4 -E 'dma_set_mask|ufs_qcom_of_match|ufs_qcom_qrd|qcom,sm8250|UFS_QCOM_LIMIT' "$S/drivers/ufs/host/ufs-qcom.c" | head -n 50
echo "=== arm-smmu-qcom.c impl0_cfg & init_context ==="
grep -n -B 2 -A 20 'qcom_smmu_500_impl ' "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" | head -n 30
sed -n '402,465p' "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c"
echo "=== Check arch/arm64/boot/dts/qcom/sm8250.dtsi ramoops / mem / ufs phy ==="
grep -n -A 25 'phy@1d87000' "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 30
echo "=== Check kstack dpu/tcpm notes ==="
cat /var/tmp/kstack-37487d7c/graph.qBgJCc/upper/build/ab30_dither-kernel-id 2>/dev/null || true