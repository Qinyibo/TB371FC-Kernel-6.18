#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== osm-l3.c defines ==="
sed -n '1,40p' "$S/drivers/interconnect/qcom/osm-l3.c"
echo "=== qcom-cpufreq-hw.c epss offsets ==="
grep -n -C 5 "reg_perf_state\|reg_dcvs_ctrl\|reg_domain_state\|epss_data" "$S/drivers/cpufreq/qcom-cpufreq-hw.c" | head -n 45
echo "=== Check arm-smmu Makefile / built-in ==="
grep -n "arm-smmu-qcom" "$S/drivers/iommu/arm/arm-smmu/Makefile"
grep "CONFIG_ARM_SMMU" /root/ack-net.A9YKhA/build/out/.config
echo "=== Check qcom_smmu_tlb_sync in arm-smmu-qcom.c ==="
grep -n -C 2 "TLB_LOOP_TIMEOUT\|TLB_SPIN_COUNT" "$S/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" "$S/drivers/iommu/arm/arm-smmu/arm-smmu.h" | head -n 20