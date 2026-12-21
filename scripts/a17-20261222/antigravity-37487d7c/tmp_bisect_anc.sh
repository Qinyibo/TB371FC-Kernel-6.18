S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom-cpufreq-hw.c probe return ==="
grep -n -A 15 "static int qcom_cpufreq_hw_driver_probe(" "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
grep -n -B 3 -A 5 "return cpufreq_register_driver" "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 2. ufs-qcom.c ufs_qcom_init ==="
grep -n -A 8 "static int ufs_qcom_init(" "$S/drivers/ufs/host/ufs-qcom.c"
grep -n -B 4 -A 8 "ufs_qcom_icc_set_bw" "$S/drivers/ufs/host/ufs-qcom.c" | tail -n 25
echo "=== 3. pcie-qcom.c probe ==="
grep -n -A 12 "static int qcom_pcie_probe(" "$S/drivers/pci/controller/dwc/pcie-qcom.c"
echo "=== 4. init/initramfs.c free_initrd ==="
grep -n -C 5 "free_initrd_mem(" "$S/init/initramfs.c"
echo "=== 5. genpd_power_off_unused ==="
grep -n -C 6 "Disabling unused power domains" "$S/drivers/pmdomain/core.c"
echo "=== 6. Are ufs-qcom.o and pcie-qcom.o built-in? ==="
grep -E "CONFIG_(SCSI_UFS_QCOM|PCIE_QCOM|ARM_QCOM_CPUFREQ_HW)=" /root/ack-net.A9YKhA/build/out/.config
echo "=== 7. Check cmdline / ufs_qcom_init exit ==="
grep -n -C 3 "ufs_qcom_init" "$S/drivers/ufs/host/ufs-qcom.c"