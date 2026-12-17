#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1
ACK=/var/tmp/ack-61865-build
OC=$OUR/out-094/.config
AC=$ACK/out/.config
echo "=== real config value differences (094 -> ACK) ==="
diff <(grep -E '^CONFIG_' "$OC" | sort) <(grep -E '^CONFIG_' "$AC" | sort) \
  | grep -E '^[<>]' | sed 's/^</OURS /; s/^>/ACK  /' > /tmp/cfgdiff.txt
wc -l < /tmp/cfgdiff.txt
echo
echo "--- clock / interconnect / pmdomain ---"
grep -iE 'CONFIG_[A-Z0-9_]*(CLK|DISPCC|GPUCC|GCC|INTERCONNECT|ICC|PMDOMAIN|RPMH|EPSS|GDSC)' /tmp/cfgdiff.txt | head -40
echo
echo "--- smmu / iommu / phy ---"
grep -iE 'CONFIG_[A-Z0-9_]*(SMMU|IOMMU|PHY)' /tmp/cfgdiff.txt | head -30
echo
echo "--- drm / msm / display ---"
grep -iE 'CONFIG_[A-Z0-9_]*(DRM|MSM|DPU|DSI)' /tmp/cfgdiff.txt | head -40
echo
echo "=== key symbols side by side ==="
for s in CONFIG_QCOM_CPUFREQ_HW CONFIG_QCOM_LLCC CONFIG_QCOM_ICC_BWMON CONFIG_INTERCONNECT_QCOM_SM8250 \
         CONFIG_INTERCONNECT_QCOM_RPMH CONFIG_INTERCONNECT_QCOM_RPMH_POSSIBLE CONFIG_QCOM_RPMHPD \
         CONFIG_QCOM_GDSC CONFIG_QCOM_COMMAND_DB CONFIG_QCOM_SMD_RPM CONFIG_ARM_SMMU \
         CONFIG_ARM_SMMU_QCOM CONFIG_ARM_SMMU_QCOM_IMPL CONFIG_QCOM_IOMMU CONFIG_DRM_MSM \
         CONFIG_QCOM_CLK_RPMH CONFIG_SM_DISPCC_8250 CONFIG_SM_GPUCC_8250 CONFIG_SM_GCC_8250 \
         CONFIG_QCOM_CLK_SAW2 CONFIG_QCOM_HFPLL CONFIG_QCOM_CLK_RPM CONFIG_QCOM_AOSS_QMP; do
    o=$(grep -E "^$s=" "$OC" || echo "# $s unset(OURS)")
    a=$(grep -E "^$s=" "$AC" || echo "# $s unset(ACK)")
    printf '%-46s OURS[%s] ACK[%s]\n' "$s" "${o#*=}" "${a#*=}"
done
echo
echo "=== modules.builtin: drm/msm, clk, interconnect ==="
diff "$OUR/out-094/modules.builtin" "$ACK/out/modules.builtin" | grep -iE 'drm|clk|icc|interconnect|smmu|iommu|phy' | head -30
