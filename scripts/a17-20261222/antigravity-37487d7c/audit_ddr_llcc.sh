#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== 1. Check live DDR/LLCC/RPMH drivers & sm8250 qnoc ==="
grep -n -E 'BCM|qcom_icc_bcm_voter_commit|rpmh_write|err' "$S/drivers/interconnect/qcom/bcm-voter.c" | head -n 45
echo "=== 2. Check llcc-qcom.c sm8250 ==="
grep -n -C 3 -E 'sm8250|sct|llcc' "$S/drivers/soc/qcom/llcc-qcom.c" | head -n 30
echo "=== 3. Check sm8250.dtsi reserved-memory & memory & llcc ==="
grep -n -A 15 -E 'system-cache-controller|llcc@|qcom,sm8250-llcc|apps_rsc:' "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 45
echo "=== 4. Check w09_run_pb in vmlinux? (check normal ddr_128m_us math) ==="
grep -n -E 'memcpy\(b, a' <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/build_w09_probe.sh
echo "=== 5. Check qcom_smmu_500 & ddr/bw/qcom-pcie/ufshc votes ==="
grep -n -C 3 'icc_set_bw' "$S/drivers/ufs/host/ufs-qcom.c" "$S/drivers/pci/controller/dwc/pcie-qcom.c" | head -n 35
echo "=== 6. Check rpmh-rsc.c error/timeout ==="
grep -n -C 2 -E 'timeout|pr_err|dev_err|WARN' "$S/drivers/soc/qcom/rpmh-rsc.c" | head -n 30
echo "=== 7. Check CONFIG_QCOM_ICC / BCM / LLCC / DDR ==="
grep -E 'CONFIG_(QCOM_LLCC|QCOM_RPMH|QCOM_QMI|INTERCONNECT_QCOM_SM8250|INTERCONNECT_QCOM_OSM_L3|ARM_QCOM_CPUFREQ|QCOM_STATS|QCOM_BWMON|QCOM_ICC)' /root/ack-net.A9YKhA/build/out/.config