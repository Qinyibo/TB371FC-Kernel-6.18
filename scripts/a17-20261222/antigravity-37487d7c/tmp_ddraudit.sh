S=/root/ack-net.A9YKhA/build/src
echo "=== 1. rpmh.c rpmh_invalidate & rpmh_write_batch ==="
sed -n '180,315p' "$S/drivers/soc/qcom/rpmh.c"
echo "=== 2. qcom-rpmh-regulator.c / sm8250 dtsi qcom,rpmh-regulator / ddr / ebi ==="
grep -n -C 5 -E "mc_virt|gem_noc|rpmhpd|qcom,sm8250-rpmhpd|llcc@" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 60
echo "=== 3. sm8250.c bcm_mc0/sh0/acv & aux_data ==="
grep -n -C 10 "bcm_mc0 =\|bcm_sh0 =\|bcm_acv =" "$S/drivers/interconnect/qcom/sm8250.c"
echo "=== 4. qcom_cpufreq_hw.c set_bw & init ==="
sed -n '72,115p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 5. Check W09X_SNAP[subsys] why wr2m=0us (ktime or vmalloc?) ==="
grep -n -C 5 "qcom,rpmh-clk\|rpmhpd" "$S/drivers/soc/qcom/rpmhpd.c" | head -n 20
grep -n -C 8 "sm8250_rpmhpd\|sm8250_ebi" "$S/drivers/pmdomain/qcom/rpmhpd.c" 2>/dev/null || true
echo "=== 6. Check drivers/interconnect/qcom/icc-rpmh.c ==="
sed -n '1,145p' "$S/drivers/interconnect/qcom/icc-rpmh.c"
echo "=== 7. Check CONFIG_QCOM_RPMPH / RPMHPD / QCOM_RPMH_REGULATOR / QCOM_CLK_RPMH ==="
grep -E "CONFIG_(QCOM_RPMH|RPMHPD|REGULATOR_QCOM_RPMH|SM_GCC_8250|INTERCONNECT_QCOM_SM8250|QCOM_LLCC|ARM_SMMU)" /root/ack-net.A9YKhA/build/out/.config | head -n 35