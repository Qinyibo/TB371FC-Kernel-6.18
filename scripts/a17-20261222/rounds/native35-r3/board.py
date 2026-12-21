"""Generate the two scoped missing init/resource patches against our isolated ACK build."""
from pathlib import Path
from difflib import unified_diff
from hashlib import sha256
v=Path(__file__).resolve().parent
def rep(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def emit(f,t,n):
 name=f.relative_to('src').as_posix()
 orig=f.read_text()
 patch=''.join(unified_diff(orig.splitlines(True),t.splitlines(True),'a/'+name,'b/'+name))
 (v/n).write_text(patch)
 print(n,sha256(orig.encode()).hexdigest(),sha256(t.encode()).hexdigest())
f=Path('src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c')
s=f.read_text()
s=rep(s,'#include <drm/drm_crtc.h>','#include <drm/drm_crtc.h>\n#include <drm/drm_managed.h>')
s=rep(s,'#include "dpu_hw_vbif.h"','#include "dpu_hw_ctl.h"\n#include "dpu_hw_intf.h"\n#include "dpu_hw_vbif.h"')
key='static int dpu_kms_hw_init(struct msm_kms *kms)\n{'
s=rep(s,key,'''/*
 * On TB371FC the firmware can leave scanout running in the boot address
 * space. Stop timing and reset the control paths before attaching the DPU
 * to its DRM address space. The normal resource manager is created later.
 */
static int dpu_kms_halt_legacy_scanout(struct dpu_kms *kms)
{
	const struct dpu_mdss_cfg *cat = kms->catalog;
	struct drm_device *dev = kms->dev;
	unsigned int i;
	int ret;

	for (i = 0; i < cat->intf_count; i++) {
		const struct dpu_intf_cfg *cfg = &cat->intf[i];
		struct dpu_hw_intf *intf;

		if (cfg->type == INTF_NONE)
			continue;
		intf = dpu_hw_intf_init(dev, cfg, kms->mmio, cat->mdss_ver);
		if (IS_ERR(intf))
			return PTR_ERR(intf);
		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, false);
		drmm_kfree(dev, intf);
	}

	for (i = 0; i < cat->ctl_count; i++) {
		struct dpu_hw_ctl *ctl;

		ctl = dpu_hw_ctl_init(dev, &cat->ctl[i], kms->mmio,
				      cat->mdss_ver, cat->mixer_count, cat->mixer);
		if (IS_ERR(ctl))
			return PTR_ERR(ctl);

		/* The native reset operation polls CTL_SW_RESET with a timeout. */
		ret = ctl->ops.reset ? ctl->ops.reset(ctl) : -EOPNOTSUPP;
		drmm_kfree(dev, ctl);
		if (ret)
			return ret;
	}

	drm_info(dev, "Disabled firmware scanout (%u interfaces, %u CTLs)\\n",
		 cat->intf_count, cat->ctl_count);
	return 0;
}

'''+key)
key='\trc = _dpu_kms_mmu_init(dpu_kms);'
s=rep(s,key,'''	if (of_machine_is_compatible("lenovo,tb371fc")) {
		rc = dpu_kms_halt_legacy_scanout(dpu_kms);
		if (rc) {
			DPU_ERROR("failed to stop firmware scanout: %d\\\\n", rc);
			goto err_pm_put;
		}
	}

'''.replace('\\\\n','\\n')+key)
emit(f,s,'01-dpu.patch')
f=Path('src/drivers/firmware/qcom/qcom_scm.c')
s=f.read_text()
key='int qcom_scm_qseecom_raw_call('
pre,s=s.split(key,1)
s=rep(s,'if (nargs > MAX_QCOM_SCM_ARGS)','if (nargs > MAX_QCOM_SCM_ARGS || (nargs && !args))')
s=rep(s,'''	mutex_lock(&qcom_scm_qseecom_call_lock);
	status = __qcom_scm_qseecom_call(&desc, &res);
	mutex_unlock(&qcom_scm_qseecom_call_lock);

	if (result)''','''	status = qcom_scm_clk_enable();
	if (status)
		return status;
	status = qcom_scm_bw_enable();
	if (status)
		goto disable_clk;

	mutex_lock(&qcom_scm_qseecom_call_lock);
	status = __qcom_scm_qseecom_call(&desc, &res);
	mutex_unlock(&qcom_scm_qseecom_call_lock);

	qcom_scm_bw_disable();
disable_clk:
	qcom_scm_clk_disable();
	if (status)
		return status;

	if (result)''')
s=rep(s,'''	if (!__scm || !__scm->dev)
		return NULL;
	return dma_alloc_coherent(__scm->dev, size, phys, GFP_KERNEL);''','''	if (!__scm || !__scm->dev || !size || size > SIZE_MAX - (PAGE_SIZE - 1))
		return NULL;
	return dma_alloc_coherent(__scm->dev, PAGE_ALIGN(size), phys, GFP_KERNEL);''')
s=rep(s,'''	if (!__scm || !__scm->dev || !virt)
		return;
	dma_free_coherent(__scm->dev, size, virt, phys);''','''	if (!__scm || !__scm->dev || !virt || !size ||
	    size > SIZE_MAX - (PAGE_SIZE - 1))
		return;
	dma_free_coherent(__scm->dev, PAGE_ALIGN(size), virt, phys);''')
emit(f,pre+key+s,'02-scm.patch')
