S=/root/ack-net.A9YKhA/build/src
echo "=== 1. Check sm8250.c cpu0/cpu4/cpu7 & ddr_stats / mc0 / sh0 aux_data ==="
grep -n -A 8 "bcm_mc0 =\|bcm_sh0 =\|bcm_acv =\|bcm_sh2 =\|bcm_sh3 =\|bcm_sh4 =" "$S/drivers/interconnect/qcom/sm8250.c"
echo "=== 2. Check arch/arm64/boot/dts/qcom/sm8250.dtsi cpu0_opp_table peak-kBps ==="
grep -n -A 12 "cpu0_opp_table:" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 20
grep -n -A 25 "cpu7_opp_table:" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 30
echo "=== 3. Check sm8250.dtsi ufs_opp_table ==="
grep -n -A 25 "ufs_opp_table:" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi"
echo "=== 4. Diff key warnings/errors in w09p_r06 vs w07_normal (0..5s) ==="
grep -E "WAR|ERR|BUG|fail|timeout|denied|mismatch|hard-reset|override|overridden|CTTW|reset|bad|corrupt|Oops|Call trace|rcu|stall|dcvsh|regulator|vreg_" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09p_r06.txt | head -n 55
echo "=== 5. Same for w07_normal (0..5s) ==="
grep -E "WAR|ERR|BUG|fail|timeout|denied|mismatch|hard-reset|override|overridden|CTTW|reset|bad|corrupt|Oops|Call trace|rcu|stall|dcvsh|regulator|vreg_" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_normal_dmesg.txt | head -n 55
echo "=== 6. Check w09p_r06 dmesg lines 570-625 (WARNING stack trace at 0.83s?) ==="
sed -n '570,625p' /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09p_r06.txt
echo "=== 7. Check w09_probe_capture? Check why w09p_r06 had dcvsh / rq / sched ==="
grep -E "1859|dcvsh|cpufreq|opp|em_|energy" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09p_r06.txt | head -n 25