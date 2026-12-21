echo "=== W09X_R09 ALL W09X_ & W08_ ==="
grep -E "W09X_SNAP|W09X_PB|W09X_BW|W09X_MEMTEST|W09X_SMMU|W09X_EPSS|W09X_DDR|W09X_BCM_HDR|W08_" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09x_r09.txt
echo "=== CHECK W09X_R09 0.816..2.205 ==="
echo "(Already read lines 635..784)"
echo "=== CHECK /sys/kernel/debug/qcom_cpufreq or dcvsh / llcc in sm8250.dtsi ==="
grep -n -C 5 "dcvsh\|llcc\|qcom,sm8250-llcc\|bwmon\|mem_lat\|ddr" /root/ack-net.A9YKhA/build/src/arch/arm64/boot/dts/qcom/sm8250.dtsi | head -n 45
echo "=== CHECK qcom_icc_bcm_voter / bcm_mc0 ==="
grep -n -A 15 "static int qcom_cpufreq_hw_cpu_init(" /root/ack-net.A9YKhA/build/src/drivers/cpufreq/qcom-cpufreq-hw.c