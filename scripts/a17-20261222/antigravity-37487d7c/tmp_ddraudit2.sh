S=/root/ack-net.A9YKhA/build/src
echo "=== 1. llcc-qcom.c probe ==="
sed -n '1720,1780p' "$S/drivers/soc/qcom/llcc-qcom.c"
grep -n -A 45 "static int qcom_llcc_probe(" "$S/drivers/soc/qcom/llcc-qcom.c"
echo "=== 2. rpmhpd.c sm8250_rpmhpds & EBI ==="
grep -n -C 12 "sm8250_rpmhpds =" "$S/drivers/pmdomain/qcom/rpmhpd.c" 2>/dev/null || true
echo "=== 3. Check custom patches / dts in /mnt/e/TB371FC-Repair-1219/build-01a291a2-r2 ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/ /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/w02/ 2>/dev/null | head -n 40
echo "=== 4. Check sm8250.dtsi llcc, cpufreq_hw, qcom-sm8250-cpufreq, apps_rsc ==="
grep -n -A 18 -E "system-cache-controller@|cpufreq_hw:|apps_rsc:|qcom,sm8250-rpmh" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 80
echo "=== 5. Check arch/arm64/boot/dts/qcom/sm8250.dtsi 15000000.iommu ==="
grep -n -A 25 "apps_smmu: iommu@15000000" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi"
echo "=== 6. Check arch/arm64/boot/dts/qcom/sm8250.dtsi ufshc ==="
grep -n -A 35 "ufs_mem_hc: ufshc@1d84000" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi"