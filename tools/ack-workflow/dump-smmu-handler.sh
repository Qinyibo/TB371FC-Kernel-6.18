#!/usr/bin/env bash
set -u
F=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/iommu/arm/arm-smmu/arm-smmu.c
awk '/static irqreturn_t arm_smmu_context_fault/{f=1} f{print} f && /^}/{exit}' "$F"
