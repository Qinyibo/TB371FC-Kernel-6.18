from pathlib import Path
from difflib import unified_diff
p=Path("drivers/gpu/drm/msm/dsi/dsi_host.c")
orig=p.read_text()
i=orig.index('int msm_dsi_host_xfer_prepare(')
j=orig.index('void msm_dsi_host_xfer_restore(',i)
a=orig[i:j]
assert 'int ret;' not in a
b=a.replace('const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;', 'const struct msm_dsi_cfg_handler *cfg_hnd = msm_host->cfg_hnd;\n\tint ret;')
old='''	pm_runtime_get_sync(&msm_host->pdev->dev);
	cfg_hnd->ops->link_clk_set_rate(msm_host);
	cfg_hnd->ops->link_clk_enable(msm_host);'''
assert old in b
b=b.replace(old,'''	ret = pm_runtime_resume_and_get(&msm_host->pdev->dev);
	if (ret < 0)
		return ret;

	ret = cfg_hnd->ops->link_clk_set_rate(msm_host);
	if (ret)
		goto put_pm;
	ret = cfg_hnd->ops->link_clk_enable(msm_host);
	if (ret)
		goto put_pm;''')
assert b.count('\treturn 0;\n}')==1
b=b.replace('\treturn 0;\n}', '''	return 0;

put_pm:
	pm_runtime_put(&msm_host->pdev->dev);
	return ret;
}''')
f=Path(__file__).resolve().with_name('03-dsi.patch')
f.write_text(''.join(unified_diff(orig.splitlines(True),(orig[:i]+b+orig[j:]).splitlines(True),'a/'+str(p),'b/'+str(p))))
