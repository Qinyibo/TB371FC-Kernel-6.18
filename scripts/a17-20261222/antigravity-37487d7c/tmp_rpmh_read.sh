S=/root/ack-net.A9YKhA/build/src
echo "=== 1. rpmh.c 300-440 ==="
sed -n '300,440p' "$S/drivers/soc/qcom/rpmh.c"
echo "=== 2. qcom-cpufreq-hw.c 255-355 ==="
sed -n '255,355p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 3. Check sm8250.dtsi apps_rsc / bcm_voter / ddr / opp-peak-kBps cpu4 & cpu7 ==="
grep -n -C 1 "opp-hz\|opp-peak-kBps" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | sed -n '66,145p'