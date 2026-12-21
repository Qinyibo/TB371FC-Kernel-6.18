#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== qcom-cpufreq-hw.c initcall & sm8250 & dcvsh ==="
grep -n -E 'init\(|module_platform_driver|dcvsh|sm8250|writel|lmh' "$S/drivers/cpufreq/qcom-cpufreq-hw.c" | head -n 45
echo "=== osm-l3.c initcall & sm8250 ==="
grep -n -E 'init\(|module_platform_driver|sm8250|writel|icc' "$S/drivers/interconnect/qcom/osm-l3.c" | head -n 35
echo "=== sm8250.dtsi cpufreq / epss_l3 / llcc ==="
grep -n -A 18 -E 'epss_l3:|cpufreq_hw:' "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 45
echo "=== Check r18 vs normal: dcvsh-irq-7 / free_initrd / qcom_cpufreq ==="
grep -n "irq/141-dcvsh\|irq/139-dcvsh\|irq/140-dcvsh" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w04_sde54_ack_r18.txt | head -n 10
echo "=== Check W07-CLEAN dmesg for dcvsh / qcom-cpufreq ==="
grep -n -iE "dcvsh|cpufreq|lmh|llcc|osm|epss" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_normal_dmesg.txt | head -n 25
echo "=== Check /root/ack-net.A9YKhA/build/out/initcall blacklist names in System.map ==="
grep -E " (qcom_cpufreq_hw_driver_init|qcom_osm_l3_driver_init|qcom_llcc_init|ufshcd_pltfrm_init|qcom_pcie_init|qcom_rpmh_init|rpmh_regulator_init)$" /root/ack-net.A9YKhA/build/out/System.map 2>/dev/null