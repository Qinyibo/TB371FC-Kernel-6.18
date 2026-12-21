S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom-cpufreq-hw.c 115-260 ==="
sed -n '115,260p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 2. qcom-cpufreq-hw.c 440-530 (fast_switch_possible?) ==="
sed -n '530,625p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 3. Check sm8250.dtsi cpu0_opp_table & cpu4_opp_table & cpu7_opp_table ==="
grep -n -C 2 "opp-peak-kBps" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 55
echo "=== 4. Check kernel/sched/cpufreq_schedutil.c & CONFIG_CPU_FREQ_DEFAULT_GOV ==="
grep -E "CONFIG_CPU_FREQ_DEFAULT_GOV|CONFIG_CPU_FREQ_GOV_" /root/ack-net.A9YKhA/build/out/.config