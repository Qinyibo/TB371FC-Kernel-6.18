#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== 1. bcm-voter.c lines 265-365 ==="
sed -n '265,365p' "$S/drivers/interconnect/qcom/bcm-voter.c"
echo "=== 2. ufs-qcom.c icc_set_bw & probe (lines 840-905, 1390-1445) ==="
sed -n '840,905p' "$S/drivers/ufs/host/ufs-qcom.c"
echo "=== 3. Check sm8250.c BCM names (MC0, SH0, ACV, etc.) ==="
grep -n -A 6 'DEFINE_QBCM' "$S/drivers/interconnect/qcom/sm8250.c" | head -n 65
echo "=== 4. Check w09_run_pb actual memcpy count via strings/objdump ==="
echo "(skip objdump, check ddr_128m vs chase1m math)"
echo "=== 5. Check qcom_stats.c ddr_stats ==="
grep -n -A 35 "ddr_stats" "$S/drivers/soc/qcom/qcom_stats.c" | head -n 40
echo "=== 6. Check sm8250.dtsi ddr / mc / qnoc ==="
grep -n -E 'qcom,sm8250-.*noc|qcom,sm8250-mc' "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi"
echo "=== 7. Check who calls icc_set_bw before t=1.5s ==="
grep -rn "icc_set_bw" "$S/drivers/cpufreq/qcom-cpufreq-hw.c" "$S/drivers/gpu/drm/msm/" "$S/drivers/pci/controller/dwc/pcie-qcom.c" "$S/drivers/usb/dwc3/" 2>/dev/null | head -n 25