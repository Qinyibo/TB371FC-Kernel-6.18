S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom_pcie_get_resources_2_7_0 (SM8250) ==="
grep -n -C 3 "pcie-sm8250" "$S/drivers/pci/controller/dwc/pcie-qcom.c"
grep -n -A 40 "static int qcom_pcie_get_resources_2_7_0(" "$S/drivers/pci/controller/dwc/pcie-qcom.c"
echo "=== 2. Check qcom_pcie_cfg_sm8250 / ops ==="
grep -n -A 18 "pcie_cfg_sm8250\|ops_1_9_0\|cfg_1_9_0" "$S/drivers/pci/controller/dwc/pcie-qcom.c" | head -n 45
echo "=== 3. Check qcom-rpmh-regulator.c Setting uV ==="
grep -n -C 15 "regulator_register" "$S/drivers/regulator/qcom-rpmh-regulator.c" | head -n 45
echo "=== 4. Check w09b_r05 vs w09b_r11 exact time diff between vreg_l18a and pcie_pre_host ==="
echo "r05: post_initrd=0.937 vreg_s4a=0.955 vreg_l18a=0.969 usb=0.969 ufs1=0.971 pcie_vdda=1.014 pcie_pre_host=1.007ms(start ~1.017)"
echo "r11: post_initrd=0.933 vreg_s4a=0.968 vreg_l18a=0.987 usb=1.004 ufs1=1.026 pcie_vdda=1.082 pcie_pre_host=1.075ms(start ~1.085)"
echo "=== 5. Check qcom-cpufreq-hw.c initcall & sm8250.dtsi genpd / rpmhpd ==="
grep -n "module_platform_driver\|subsys_initcall\|device_initcall\|late_initcall\|core_initcall\|arch_initcall" "$S/drivers/cpufreq/qcom-cpufreq-hw.c" "$S/drivers/regulator/qcom-rpmh-regulator.c" "$S/drivers/pci/controller/dwc/pcie-qcom.c" "$S/drivers/ufs/host/ufs-qcom.c" "$S/drivers/ufs/host/ufshcd-pltfrm.c" 2>/dev/null
echo "=== 6. Check sm8250_rpmhpd_init / vreg_s4a/s6a/l18a in W09B_R05/R11/NORMAL ==="
grep -n "vreg_s4a\|vreg_s6a\|vreg_s5a\|vreg_l18a" "$S/arch/arm64/boot/dts/qcom/"sm8250*.dts* 2>/dev/null | head -n 30