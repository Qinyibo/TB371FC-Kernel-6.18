"""Run in scratch ACK dp directory after verifying V2 and both base hashes."""
from pathlib import Path
from hashlib import sha256
import difflib,sys
base=Path(sys.argv[1])
v=Path(__file__).resolve().parent
ctrl=Path('dp_ctrl.c')
disp=Path('dp_display.c')
c=(base/'v2.c').read_text()
s=(base/disp).read_text()
assert sha256(s.encode()).hexdigest()=='076afa5ae9d14efa33ff82ef51fb5d89fb956d895b14c12b9a66d581a37c5ecb'
assert sha256((base/ctrl).read_bytes()).hexdigest()=='2f968ae23b8188b476493d9c702aea3026b3cb4bd0e9c2bba086a5178d534eac'
def sub(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)
c=sub(c,'\t\tmsm_dp_ctrl_core_clk_enable(msm_dp_ctrl);','''\t\tret = msm_dp_ctrl_core_clk_enable(msm_dp_ctrl);
\t\tif (ret)
\t\t\treturn ret;''')
# Do not run off() if enable_mainlink_clocks already rolled back.
i=c.index('int msm_dp_ctrl_on_stream(')
j=c.index('void msm_dp_ctrl_off_link_stream(',i)
x=c[i:j]
x=sub(x,'\t\t\tgoto end;\n\t\t}\n\t}\n\n\tret = clk_set_rate','\t\t\treturn ret;\n\t\t}\n\t}\n\n\tret = clk_set_rate')
x=sub(x,'''\t\t\tif (ctrl->stream_clks_on) {
\t\t\t\tclk_disable_unprepare(ctrl->pixel_clk);
\t\t\t\tctrl->stream_clks_on = false;
\t\t\t}
''','')
x=x.replace('goto end;', 'goto err_link;')
x=sub(x,'ret = msm_dp_ctrl_wait4video_ready(ctrl);\n\tif (ret)\n\t\treturn ret;', 'ret = msm_dp_ctrl_wait4video_ready(ctrl);\n\tif (ret)\n\t\tgoto err_link;')
x=sub(x,'end:\n\treturn ret;', '''\treturn 0;

err_link:
\t/* The bridge will skip display_disable() for an unpowered stream. */
\tmsm_dp_ctrl_off(msm_dp_ctrl);
\tdev_pm_opp_set_rate(ctrl->dev, 0);
\treturn ret;''')
c=c[:i]+x+c[j:]
s=sub(s,'\tmsm_dp_display_enable(msm_dp_display, force_link_train);','''\trc = msm_dp_display_enable(msm_dp_display, force_link_train);
\tif (rc) {
\t\tDRM_ERROR("DP stream enable failed, rc=%d\\n", rc);
\t\tmsm_dp_display_host_phy_exit(msm_dp_display);
\t\tmsm_dp_display->hpd_state = ST_DISPLAY_OFF;
\t\tgoto out_unlock;
\t}''')
s=sub(s,'\t\tmsm_dp_display_disable(msm_dp_display);\n\t}', '''\t\tmsm_dp_display_disable(msm_dp_display);
\t\tmsm_dp_display->hpd_state = ST_DISPLAY_OFF;
\t\tgoto out_unlock;
\t}''')
s=sub(s,'\tmsm_dp_display->hpd_state = ST_CONNECTED;\n\n\tdrm_dbg_dp(dp->drm_dev, "type=%d Done\\n", dp->connector_type);','''\tmsm_dp_display->hpd_state = ST_CONNECTED;

\tdrm_dbg_dp(dp->drm_dev, "type=%d Done\\n", dp->connector_type);
out_unlock:''')
i=s.index('void msm_dp_bridge_atomic_post_disable(')
p=s[i:]
p=sub(p,'\tmutex_lock(&msm_dp_display->event_mutex);\n\n\thpd_state = msm_dp_display->hpd_state;', '''\tmutex_lock(&msm_dp_display->event_mutex);

\t/* A failed stream was already unwound, possibly followed by unplug. */
\tif (!dp->power_on && (msm_dp_display->hpd_state == ST_DISPLAY_OFF ||
\t\t\t      msm_dp_display->hpd_state == ST_DISCONNECTED))
\t\tgoto out_put;

\thpd_state = msm_dp_display->hpd_state;''')
p=sub(p,'\tpm_runtime_put_sync(&dp->pdev->dev);\n\tmutex_unlock(&msm_dp_display->event_mutex);','out_put:\n\tpm_runtime_put_sync(&dp->pdev->dev);\n\tmutex_unlock(&msm_dp_display->event_mutex);')
s=s[:i]+p
patch=''
for path,new,old in ((ctrl,c,base/'v2.c'),(disp,s,base/disp)):
    path.write_text(new)
    name='drivers/gpu/drm/msm/dp/'+path.name
    patch+=''.join(difflib.unified_diff(old.read_text().splitlines(True),new.splitlines(True),'a/'+name,'b/'+name))
(v/'36-after-v2.patch').write_bytes(patch.encode())
