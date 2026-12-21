S=/root/ack-net.A9YKhA/build/src
echo "=== 1. bcm-voter.c 1-265 (compact) ==="
sed -n '1,140p' "$S/drivers/interconnect/qcom/bcm-voter.c"
echo "---"
sed -n '180,265p' "$S/drivers/interconnect/qcom/bcm-voter.c"
echo "=== 2. qcom-cpufreq-hw.c reg_domain_state & bw ==="
sed -n '72,132p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
grep -n -C 5 "domain_state\|reg_perf_state" "$S/drivers/cpufreq/qcom-cpufreq-hw.c" | head -n 30
echo "=== 3. init/main.c free_initmem ==="
grep -n -C 6 "free_initmem();" "$S/init/main.c"
echo "=== 4. EM & Freeing initrd across ALL bad boots vs normal ==="
for f in w07_normal_dmesg.txt w07_rbt_r01.txt w07_rbt_r07.txt w07_rbt_r15.txt w08x3_r08.txt w09p_r06.txt; do
  echo "--- $f ---"
  grep -E "EM: created|vreg_s4a|vreg_l18a|Freeing initrd|Freeing unused|init first stage|Loaded kernel module /lib/modules/mhi.ko|Loading module /lib/modules/mhi.ko" "/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/$f" | head -n 12
done
echo "=== 5. Check dpu-kms-w07-clean.patch exists ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07-build/dpu-kms-w07-clean.patch