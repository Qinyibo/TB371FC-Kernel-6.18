S=/root/ack-net.A9YKhA/build/src
echo "=== 1. pcie-qcom.c 1850-1980 ==="
sed -n '1850,1980p' "$S/drivers/pci/controller/dwc/pcie-qcom.c"
echo "=== 2. ufs-qcom.c 1504-1575 ==="
sed -n '1504,1575p' "$S/drivers/ufs/host/ufs-qcom.c"
echo "=== 3. w09b_r05.txt 1450-1560 (check vold-failed EROFS?) ==="
grep -n -E "erofs|bogus|failed to|W08_|vold|apexd|Mode Sense|Sector size|Device not found|clk|genpd|vreg_|qcom-pcie" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09b_r05.txt | head -n 60