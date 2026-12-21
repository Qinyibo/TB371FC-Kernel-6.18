from pathlib import Path
from hashlib import sha256
import difflib
p=Path('dp_display.c')
s=old=p.read_text()
assert sha256(s.encode()).hexdigest()=='22ce4a102ad13273ff3f92c610c9f310d69c72e1390e8e17dafdfa14081e6612'
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('static void msm_dp_display_host_init(struct msm_dp_display_private *dp)\n{','static int msm_dp_display_host_init(struct msm_dp_display_private *dp)\n{\n\tint ret;\n')
sub('\tmsm_dp_ctrl_core_clk_enable(dp->ctrl);','\tret = msm_dp_ctrl_core_clk_enable(dp->ctrl);\n\tif (ret)\n\t\treturn ret;\n')
sub('dp->core_initialized = true;','dp->core_initialized = true;\n\treturn 0;')
a=s.index('static int msm_dp_pm_runtime_resume(')
b=s.index('\n\n',s.index('dev_get_dp_display_private(dev);',a))
s=s[:b]+'\n\tint ret;'+s[b:]
sub('\tmsm_dp_display_host_init(dp);','\tret = msm_dp_display_host_init(dp);\n\tif (ret)\n\t\treturn ret;\n')
i=s.index('void msm_dp_bridge_atomic_enable(')
j=s.index('void msm_dp_bridge_atomic_disable(',i)
x=s[i:j]
x=x.replace('if (pm_runtime_resume_and_get(&dp->pdev->dev)) {','if (dp->power_on)\n\t\tgoto out_unlock;\n\n\tif (pm_runtime_resume_and_get(&dp->pdev->dev)) {')
x=x.replace('\t\tmutex_unlock(&msm_dp_display->event_mutex);\n\t\treturn;', '\t\tgoto out_unlock;',1)
x=x.replace('\t\tmutex_unlock(&msm_dp_display->event_mutex);\n\t\treturn;', '\t\tgoto out_put;')
x=x.replace('msm_dp_display->hpd_state = ST_DISPLAY_OFF;\n\t\tgoto out_unlock;', 'msm_dp_display->hpd_state = ST_DISPLAY_OFF;\n\t\tgoto out_put;')
assert x.count('goto out_put;')==4
x=x.replace('out_unlock:\n','''\tgoto out_unlock;

out_put:
\tpm_runtime_put_sync(&dp->pdev->dev);
out_unlock:
''')
s=s[:i]+x+s[j:]
i=s.index('\t/* A failed stream was already unwound')
j=s.index('\thpd_state = msm_dp_display->hpd_state;',i)
s=s[:i]+'''\t/* Only a successful enable transfers its PM reference here. */
\tif (!dp->power_on) {
\t\tmutex_unlock(&msm_dp_display->event_mutex);
\t\treturn;
\t}

'''+s[j:]
sub('out_put:\n\tpm_runtime_put_sync(&dp->pdev->dev);\n\tmutex_unlock','\tpm_runtime_put_sync(&dp->pdev->dev);\n\tmutex_unlock')
sub('\tif (pm_runtime_resume_and_get(&msm_dp_display->pdev->dev)) {','\tif (msm_dp_display->internal_hpd) {\n\t\tmutex_unlock(&dp->event_mutex);\n\t\treturn;\n\t}\n\tif (pm_runtime_resume_and_get(&msm_dp_display->pdev->dev)) {')
sub('\tmsm_dp_aux_hpd_intr_disable(dp->aux);','\tif (!msm_dp_display->internal_hpd) {\n\t\tmutex_unlock(&dp->event_mutex);\n\t\treturn;\n\t}\n\tmsm_dp_aux_hpd_intr_disable(dp->aux);')
p.write_text(s)
name='drivers/gpu/drm/msm/dp/dp_display.c'
Path(__file__).with_name('36-pm.patch').write_bytes(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'a/'+name,'b/'+name)).encode())
