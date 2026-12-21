S=/root/ack-net.A9YKhA/build/src
sed -n '350,490p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== CHECK kernel/reboot.c or dts cpu0/4/7_opp_table ==="
grep -n -C 2 "opp-hz\|opp-peak-kBps" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | sed -n '1,65p'