#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== 1. Check arm-smmu.c & CPRE_ERRATA & CB_SCTLR ==="
grep -n -C 3 -E 'CPRE_ERRATA|ARM_SMMU_CB_SCTLR|SCTLR_CACHE|SHCFG' "$S/drivers/iommu/arm/arm-smmu/arm-smmu.c" | head -n 40
echo "=== 2. Check ufshcd.c use_mcq_mode & dma_set_mask & blk_mq ==="
grep -n -C 3 -E 'use_mcq_mode|dma_set_mask|auto_hibern8|UFSHCD_QUIRK_BROKEN_64BIT' "$S/drivers/ufs/core/ufshcd.c" | head -n 45
echo "=== 3. Check sm8250.dtsi osm_l3 / cpufreq / ramoops / mem / reserved ==="
grep -n -A 12 -E 'ramoops|osm-l3|l3-cpu|epss|cpufreq-hw' "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 45
echo "=== 4. Check kernel/reboot.c callers & bootreason ==="
grep -n -C 5 "reboot,bootloader" "$S/kernel/reboot.c" 2>/dev/null || true
echo "=== 5. Check W08-XRAY r01 exact line timestamps for sda/sdc/sde/ufshc ==="
grep -n -E "ufshcd|scsi host0|\[sda\]|\[sdb\]|\[sdc\]|\[sdd\]|\[sde\]|\[sdf\]" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_normal_dmesg.txt | head -n 30