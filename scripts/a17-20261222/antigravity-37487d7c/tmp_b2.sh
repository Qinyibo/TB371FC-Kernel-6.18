S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom-cpufreq-hw.c probe tail ==="
sed -n '695,745p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 2. ufs-qcom.c ufs_qcom_init tail ==="
sed -n '1575,1630p' "$S/drivers/ufs/host/ufs-qcom.c"
echo "=== 3. pcie-qcom.c qcom_pcie_probe tail ==="
sed -n '1970,2045p' "$S/drivers/pci/controller/dwc/pcie-qcom.c"
echo "=== 4. init/initramfs.c populate_rootfs tail ==="
sed -n '745,768p' "$S/init/initramfs.c"