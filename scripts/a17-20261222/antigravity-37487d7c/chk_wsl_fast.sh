#!/bin/sh
N=/root/ack-net.A9YKhA
echo "=== CONFIG ==="
grep -E '^CONFIG_(ARM64_ERRATUM|ARM64_WORKAROUND|SCSI_UFS|UFS_|ARM_SMMU|QCOM_SMMU|PAGE_POISON|DEBUG_PAGEALLOC|INIT_ON_|DMA_|SWIOTLB|IOMMU_|QCOM_LLCC|QCOM_RPMH|ARM_QCOM_CPUFREQ|CPU_FREQ_DEFAULT|CRYPTO_LZ4|EROFS_)' "$N/build/out/.config"
echo "=== ufs-qcom.c sm8250/quirks/dma ==="
grep -n -E 'DMA|CAP_|QUIRK|dma_coherent|hba->quirks|MCQ|clkgate|clkscale|auto_hibern8|sm8250|coherent|vdd' "$N/build/src/drivers/ufs/host/ufs-qcom.c" | head -n 55
echo "=== arm-smmu-qcom.c sm8250 ==="
grep -n -B 2 -A 10 'sm8250' "$N/build/src/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" 2>/dev/null
echo "=== sm8250.dtsi iommu@15000000 tail ==="
sed -n '5875,5980p' "$N/build/src/arch/arm64/boot/dts/qcom/sm8250.dtsi" | grep -E 'dma-|compatible|iommu|stream|qcom'
echo "=== network.diff ==="
cat "$N/build/network.diff" 2>/dev/null
echo "=== CHECK kstack/w07 build patches ==="
ls -la "$N/build/pre-attach" /var/tmp/w8-01a2965a/ 2>/dev/null