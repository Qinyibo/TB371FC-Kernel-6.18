#!/bin/sh
S=/root/ack-net.A9YKhA/build/src
echo "=== Check w09p_r06.txt for ANY rpmh/llcc/icc/dcvsh/err/warn ==="
grep -iE "rpmh|llcc|bwmon|qnoc|icc|thermal|dcvsh|throttle|overcurrent|brownout|ocp|undervolt|error|fail" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09p_r06.txt | grep -vE "hw recovery|Fixed dependency|dummy regulator|vdd-hba|linker:|apexd-bootstrap: Found|Unknown|cannot set|Unable to read|Failed to copy" | head -n 45
echo "=== Check kernel_restart caller context / irqs on r06? Check w09p_r06 cpu freqs & mod ratios ==="
echo "=== Check qcom_icc_bcm_voter / ddr bwmon / llcc-qcom sm8250 in source ==="
grep -n -C 5 "sm8250" "$S/drivers/soc/qcom/llcc-qcom.c" | head -n 25
grep -n -C 4 "sm8250" "$S/drivers/interconnect/qcom/sm8250.c" | head -n 25
grep -n -A 15 "icc-bwmon\|qcom_bwmon" "$S/drivers/soc/qcom/icc-bwmon.c" | head -n 25
echo "=== Check TB371FC dtb vs sm8250.dtsi for llcc / bwmon / ddr / sram ==="
grep -n -A 12 "llcc_bwmon:" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi" | head -n 20