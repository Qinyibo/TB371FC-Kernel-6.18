#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom_smmu_tlb_sync & arm-smmu-qcom.h ==="
sed -n '45,105p' "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c"
sed -n '1,55p' "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.h"
echo "=== 2. CONFIG_ARM_SMMU_QCOM_DEBUG & CSD_LOCK_WAIT_DEBUG ==="
grep -E 'CONFIG_(ARM_SMMU_QCOM_DEBUG|CSD_LOCK_WAIT_DEBUG|DMA_API_DEBUG)' /root/ack-net.A9YKhA/build/out/.config || true
echo "=== 3. CTTW / overridden / address translation ops in arm-smmu.c ==="
grep -n -C 3 -E 'overridden|CTTW|COHERENT_WALK|address translation|iova_to_phys' "$S/drivers/iommu/arm/arm-smmu/arm-smmu.c" | head -n 45
echo "=== 4. Broken broadcast TLBI completion ==="
grep -rn -C 3 "Broken broadcast TLBI\|WORKAROUND_REPEAT_TLBI\|ARM64_WORKAROUND_REPEAT_TLBI" "$S/arch/arm64/" | head -n 40
echo "=== 5. qcom_icc_set in icc-rpmh.c ==="
sed -n '105,155p' "$S/drivers/interconnect/qcom/icc-rpmh.c"
echo "=== 6. icc_sync_state in drivers/interconnect/core.c ==="
grep -n -A 25 "void icc_sync_state(" "$S/drivers/interconnect/core.c" | head -n 30
echo "=== 7. qcom-cpufreq-hw.c & osm-l3.c perf_state offsets ==="
grep -n -A 18 "cpufreq_epss_hw_data\|qcom_cpufreq_epss" "$S/drivers/cpufreq/qcom-cpufreq-hw.c" | head -n 25
grep -n -A 15 "epss_l3_perf_state" "$S/drivers/interconnect/qcom/osm-l3.c" | head -n 20
echo "=== 8. dcache_*_nosync in arch/arm64/mm ==="
grep -n -C 2 "nosync" "$S/arch/arm64/mm/dma-mapping.c" 2>/dev/null | head -n 20
echo "=== 9. grep logs for overridden / kaslr / sync_state / CTTW / ATOS / address translation ==="
grep -niE "overridden|kaslr|sync_state|cttw|address translation|smmu.*timeout|tlb.*sync" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_normal_dmesg.txt /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w08x3_r08.txt /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_rbt_r01.txt | head -n 25