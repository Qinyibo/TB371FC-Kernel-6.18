#!/usr/bin/env bash
# 108: SMMU/display instrumentation. Behaviour unchanged, logs rate-limited.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/108-instr.log
: > "$LOG"; exec >> "$LOG" 2>&1
G=$ACKSRC/drivers/gpu/drm/msm

echo "== A. msm_fb.c: IOVA range =="
python3 - "$G/msm_fb.c" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
old = '''		pr_err("TB371FC_FB fb=%u plane=%d iova=%#llx size=%zu vm=%ps ret=%d\\n",
		       fb->base.id, i, (unsigned long long)msm_fb->iova[i],
		       fb->obj[i]->size, vm, ret);'''
new = '''		if (ret == 0)
			pr_err("TB371FC_FB fb=%u plane=%d iova=%#llx end=%#llx size=%zu vm=%ps\\n",
			       fb->base.id, i,
			       (unsigned long long)msm_fb->iova[i],
			       (unsigned long long)(msm_fb->iova[i] + fb->obj[i]->size - 1),
			       fb->obj[i]->size, vm);'''
if new in s: print('already'); 
elif old in s: open(p,'w').write(s.replace(old,new,1)); print('patched')
else: print('ANCHOR MISSING')
PY

echo
echo "== B. dsi_dma_base_get_6g: TX IOVA range =="
python3 - "$G/dsi/dsi_host.c" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_DSITX' in s:
    print('already')
    sys.exit(0)
anchor = "int dsi_dma_base_get_6g(struct msm_dsi_host *msm_host, uint64_t *dma_base)\n{\n"
if anchor not in s:
    raise SystemExit('anchor missing')
body_start = s.index(anchor) + len(anchor)
# find the return of the pin call inside this function
end = s.index("\n}", body_start)
body = s[body_start:end]
marker = '''
	{
		static int n;
		if (n++ < 20)
			pr_err("TB371FC_DSITX iova=%#llx size=%zu end=%#llx vm=%ps\\n",
			       (unsigned long long)*dma_base,
			       msm_host->tx_gem_obj->size,
			       (unsigned long long)(*dma_base + msm_host->tx_gem_obj->size - 1),
			       msm_host->vm);
	}
'''
s = s[:end] + marker + s[end:]
open(p,'w').write(s)
print('patched')
PY

echo
echo "== C. sspp source address: write + read-back =="
python3 - "$G/disp/dpu1/dpu_hw_sspp.c" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_SSPP' in s:
    print('already')
    sys.exit(0)
anchor = """	DPU_REG_WRITE(&ctx->hw, SSPP_SRC_YSTRIDE0, ystride0);
	DPU_REG_WRITE(&ctx->hw, SSPP_SRC_YSTRIDE1, ystride1);
}"""
new = """	DPU_REG_WRITE(&ctx->hw, SSPP_SRC_YSTRIDE0, ystride0);
	DPU_REG_WRITE(&ctx->hw, SSPP_SRC_YSTRIDE1, ystride1);

	{
		static int n;
		if (n++ < 40)
			pr_err("TB371FC_SSPP rect=%d want=[%#x %#x %#x %#x] read=[%#x %#x %#x %#x] pitch=[%u %u]\\n",
			       pipe->multirect_index,
			       layout->plane_addr[0], layout->plane_addr[1],
			       layout->plane_addr[2], layout->plane_addr[3],
			       DPU_REG_READ(&ctx->hw, SSPP_SRC0_ADDR),
			       DPU_REG_READ(&ctx->hw, SSPP_SRC1_ADDR),
			       DPU_REG_READ(&ctx->hw, SSPP_SRC2_ADDR),
			       DPU_REG_READ(&ctx->hw, SSPP_SRC3_ADDR),
			       layout->plane_pitch[0], layout->plane_pitch[2]);
	}
}"""
if new in s: print('already')
elif anchor in s: open(p,'w').write(s.replace(anchor,new,1)); print('patched')
else: print('ANCHOR MISSING')
PY

echo
echo "== D. arm-smmu: iommu_iova_to_phys on fault =="
python3 - "$ACKSRC/drivers/iommu/arm/arm-smmu/arm-smmu.c" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_SMMU' in s:
    print('already')
    sys.exit(0)
anchor = """	if (ret == -ENOSYS && __ratelimit(&rs))
		arm_smmu_print_context_fault_info(smmu, idx, &cfi);"""
new = """	if (ret == -ENOSYS && __ratelimit(&rs))
		arm_smmu_print_context_fault_info(smmu, idx, &cfi);

	if (ret == -ENOSYS) {
		static int n;
		if (n++ < 20)
			pr_err("TB371FC_SMMU cbndx=%d iova=%#llx phys=%#llx wnr=%d dom=%ps\\n",
			       idx, (unsigned long long)cfi.iova,
			       (unsigned long long)iommu_iova_to_phys(&smmu_domain->domain,
								      cfi.iova),
			       !!(cfi.fsynr & ARM_SMMU_CB_FSYNR0_WNR),
			       &smmu_domain->domain);
	}"""
if new in s: print('already')
elif anchor in s: open(p,'w').write(s.replace(anchor,new,1)); print('patched')
else: print('ANCHOR MISSING')
PY

echo
echo "== E. kms VM creation timestamp =="
python3 - "$G/msm_kms.c" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
if 'TB371FC_KMSVM' in s:
    print('already')
    sys.exit(0)
import re
m = re.search(r'struct drm_gpuvm \*msm_kms_init_vm\(struct drm_device \*dev, struct device \*mdss_dev\)\n\{\n', s)
if not m:
    print('ANCHOR MISSING')
    sys.exit(0)
pos = m.end()
s = s[:pos] + '\tpr_err("TB371FC_KMSVM enter mdss=%s\\n", dev_name(mdss_dev));\n' + s[pos:]
open(p,'w').write(s)
print('patched')
PY

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|warning: .*TB371FC|OBJCOPY' | tail -12
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
