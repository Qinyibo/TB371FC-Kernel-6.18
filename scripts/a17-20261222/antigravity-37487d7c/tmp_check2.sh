S=/root/ack-net.A9YKhA/build/src
echo "=== bcm-voter.c 340-390 ==="
sed -n '340,390p' "$S/drivers/interconnect/qcom/bcm-voter.c"
echo "=== init/main.c kernel_init_freeable & kernel_init ==="
sed -n '1545,1615p' "$S/init/main.c"
echo "=== Check bcm-voter.o built-in? ==="
grep -n "bcm-voter\|qcom_icc" /root/ack-net.A9YKhA/build/out/modules.builtin 2>/dev/null | head -n 10
grep -n "CONFIG_INTERCONNECT_QCOM_BCM_VOTER" /root/ack-net.A9YKhA/build/out/.config
echo "=== Check qcom_icc_bcm_voter_commit callers / sm8250 qcom-pcie/ufs/cpufreq ==="
grep -n "qcom_icc_bcm_voter_commit" "$S/drivers/interconnect/qcom/"*.c | head -n 15
echo "=== Check w09probe-build & init/initramfs.c ==="
grep -n "Freeing initrd memory" "$S/init/initramfs.c"
echo "=== Check drivers/soc/qcom/llcc-qcom.c reg base / sm8250 ==="
grep -n -C 2 "llcc" "$S/drivers/interconnect/qcom/sm8250.c" | head -n 10