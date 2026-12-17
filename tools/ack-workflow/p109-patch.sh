#!/usr/bin/env bash
# 109: stop the bootloader's live scanout before the display IOMMU context is
# switched.  Insertion point per review: after the catalog is known and after
# pm_runtime_resume_and_get() succeeded, immediately before _dpu_kms_mmu_init().
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/109-takeover.log
: > "$LOG"; exec >> "$LOG" 2>&1
K=$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c

python3 - "$K" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if 'dpu_kms_halt_legacy_scanout' in s:
    print('already patched')
    sys.exit(0)

helper = r'''
/*
 * TB371FC: the bootloader hands over a live scanout.  Its SSPP keeps fetching
 * from the physical framebuffer address, which has no translation in the
 * display IOMMU page tables we are about to install - that is exactly the
 * context fault seen at 0x9c0xxxxx (iova_to_phys == 0).
 * Stop the pixel stream, let the outstanding flushes drain, abort the control
 * path, and only then allow the context switch.  If we cannot confirm the old
 * DMA is gone, fail the probe instead of switching underneath a live fetch.
 */
static int dpu_kms_halt_legacy_scanout(struct dpu_kms *dpu_kms)
{
	struct drm_device *dev = dpu_kms->dev;
	const struct dpu_mdss_cfg *cat = dpu_kms->catalog;
	struct dpu_hw_intf *intf;
	struct dpu_hw_ctl *ctl;
	u32 pending;
	int i, retry, left = 0;

	for (i = 0; i < cat->intf_count; i++) {
		if (cat->intf[i].type == INTF_NONE)
			continue;

		intf = dpu_hw_intf_init(dev, &cat->intf[i], dpu_kms->mmio,
					cat->mdss_ver);
		if (IS_ERR(intf))
			continue;

		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, 0);

		kfree(intf);
	}

	for (i = 0; i < cat->ctl_count; i++) {
		ctl = dpu_hw_ctl_init(dev, &cat->ctl[i], dpu_kms->mmio,
				      cat->mdss_ver, cat->mixer_count,
				      cat->mixer);
		if (IS_ERR(ctl))
			continue;

		for (retry = 0; retry < 200; retry++) {
			pending = ctl->ops.get_pending_flush ?
				  ctl->ops.get_pending_flush(ctl) : 0;
			if (!pending)
				break;
			usleep_range(500, 1000);
		}

		/* Abort whatever is still outstanding on this control path. */
		if (ctl->ops.reset)
			ctl->ops.reset(ctl);

		pending = ctl->ops.get_pending_flush ?
			  ctl->ops.get_pending_flush(ctl) : 0;
		if (pending) {
			DPU_ERROR("ctl %d still pending after reset: %#x\n",
				  i, pending);
			left++;
		}

		kfree(ctl);
	}

	pr_err("TB371FC_TAKEOVER legacy scanout halted intf=%d ctl=%d stuck=%d\n",
	       cat->intf_count, cat->ctl_count, left);

	return left ? -EBUSY : 0;
}

'''

anchor = "static int dpu_kms_hw_init(struct msm_kms *kms)\n{\n"
if anchor not in s:
    raise SystemExit("hw_init anchor missing")
s = s.replace(anchor, helper + anchor, 1)

call_anchor = """	/*
	 * Now we need to read the HW catalog and initialize resources such as
	 * clocks, regulators, GDSC/MMAGIC, ioremap the register ranges etc
	 */
	rc = _dpu_kms_mmu_init(dpu_kms);"""
new_call = """	/*
	 * TB371FC: stop the bootloader's live scanout before the display MMU
	 * context is installed.  Fail hard rather than switch underneath it.
	 */
	rc = dpu_kms_halt_legacy_scanout(dpu_kms);
	if (rc) {
		DPU_ERROR("legacy scanout still active: %d\\n", rc);
		goto err_pm_put;
	}

	/*
	 * Now we need to read the HW catalog and initialize resources such as
	 * clocks, regulators, GDSC/MMAGIC, ioremap the register ranges etc
	 */
	rc = _dpu_kms_mmu_init(dpu_kms);"""

if call_anchor not in s:
    raise SystemExit("mmu_init call anchor missing")
s = s.replace(call_anchor, new_call, 1)

for inc in ('dpu_hw_intf.h', 'dpu_hw_ctl.h'):
    if f'#include "{inc}"' not in s:
        first = s.index('#include "')
        s = s[:first] + f'#include "{inc}"\n' + s[first:]

open(p, 'w').write(s)
print("patched dpu_kms.c")
PY

echo
echo "== verify insertion =="
grep -n 'dpu_kms_halt_legacy_scanout\|TB371FC_TAKEOVER' "$K" | head

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|warning: .*halt_legacy|OBJCOPY' | tail -12
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
